"""Product catalog API endpoints.

Public endpoints: /api/v1/products (list, detail, recommendations, apply)
Admin endpoints: /api/v1/admin/products (CRUD, seed)

Products are shared data — no RLS. Public responses never expose
affiliate fields (FTC compliance). Admin endpoints gated by
ADMIN_USER_IDS env-var guard.
"""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_admin_user_id, get_authed_db
from app.middleware.auth import get_current_user_id
from app.models.base import Bureau
from app.models.product import (
    DataConfidence,
    Product,
    ProductCategory,
    ProductType,
)
from app.models.score import ScoringModel
from app.schemas.products import (
    ProductAdminResponse,
    ProductCreate,
    ProductListResponse,
    ProductResponse,
    ProductUpdate,
    SeedResult,
)
from app.schemas.recommendations import (
    ApplyResponse,
    CriterionResultResponse,
    ProductRecommendationResponse,
    RecommendationListResponse,
    SpecialRequirementResultResponse,
)
from app.services.approval_matching import get_recommendations
from app.utils import enum_val

logger = logging.getLogger(__name__)

public_router = APIRouter(prefix="/api/v1/products", tags=["products"])
admin_router = APIRouter(prefix="/api/v1/admin/products", tags=["products-admin"])

_VALID_PRODUCT_TYPES = {e.value for e in ProductType}
_VALID_CATEGORIES = {e.value for e in ProductCategory}
_VALID_DATA_CONFIDENCES = {e.value for e in DataConfidence}
_VALID_SCORING_MODELS = {e.value for e in ScoringModel}
_VALID_BUREAUS = {e.value for e in Bureau}

_ENUM_FIELDS = {
    "product_type": (_VALID_PRODUCT_TYPES, "INVALID_PRODUCT_TYPE"),
    "category": (_VALID_CATEGORIES, "INVALID_CATEGORY"),
    "data_confidence": (_VALID_DATA_CONFIDENCES, "INVALID_DATA_CONFIDENCE"),
    "preferred_scoring_model": (_VALID_SCORING_MODELS, "INVALID_SCORING_MODEL"),
    "preferred_bureau": (_VALID_BUREAUS, "INVALID_BUREAU"),
}

# SQLAlchemy Enum() stores member **names** (e.g. "CREDIT_CARD") by default,
# not member values ("credit_card").  Seed data and API payloads use lowercase
# values, so we must convert to the Python enum member before assigning to
# the ORM model.
_VALUE_TO_ENUM = {
    "product_type": ProductType,
    "category": ProductCategory,
    "data_confidence": DataConfidence,
    "preferred_scoring_model": ScoringModel,
}


def _coerce_enums(fields: dict) -> dict:
    """Convert lowercase enum values to Python enum members for ORM storage."""
    for key, enum_cls in _VALUE_TO_ENUM.items():
        val = fields.get(key)
        if val is not None and isinstance(val, str):
            fields[key] = enum_cls(val)
    return fields


def _product_to_response(p: Product) -> ProductResponse:
    return ProductResponse(
        id=p.id,
        issuer=p.issuer,
        product_name=p.product_name,
        product_type=enum_val(p.product_type),
        category=enum_val(p.category),
        data_confidence=enum_val(p.data_confidence),
        preferred_scoring_model=enum_val(p.preferred_scoring_model) if p.preferred_scoring_model else None,
        preferred_bureau=p.preferred_bureau,
        min_fico_score=p.min_fico_score,
        min_income=p.min_income,
        max_utilization=p.max_utilization,
        max_dti=p.max_dti,
        min_account_age_months=p.min_account_age_months,
        max_inquiries_12mo=p.max_inquiries_12mo,
        special_requirements=p.special_requirements,
        annual_fee=p.annual_fee,
        signup_bonus_description=p.signup_bonus_description,
        is_active=p.is_active,
        last_verified_at=p.last_verified_at,
        created_at=p.created_at,
        updated_at=p.updated_at,
    )


def _product_to_admin_response(p: Product) -> ProductAdminResponse:
    base = _product_to_response(p)
    return ProductAdminResponse(
        **base.model_dump(),
        affiliate_url=p.affiliate_url,
        affiliate_commission_cents=p.affiliate_commission_cents,
    )


def _validate_enums(**fields: str | None) -> None:
    """Validate enum string values, raising 422 on invalid input."""
    for field_name, value in fields.items():
        if value is None:
            continue
        valid_set, error_code = _ENUM_FIELDS[field_name]
        if value not in valid_set:
            raise HTTPException(
                status_code=422,
                detail={
                    "error_code": error_code,
                    "message": f"Invalid {field_name}. Must be one of: {sorted(valid_set)}",
                },
            )


# ---------------------------------------------------------------------------
# Public endpoints
# ---------------------------------------------------------------------------


@public_router.get("", response_model=ProductListResponse)
def list_products(
    request: Request,
    _user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    issuer: str | None = Query(None),
    category: str | None = Query(None),
    product_type: str | None = Query(None),
    min_score: int | None = Query(None, description="Filter products where min_fico_score is NULL or <= this value"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> ProductListResponse:
    """List active products with optional filters."""
    query = db.query(Product).filter(Product.is_active.is_(True))

    if issuer:
        query = query.filter(Product.issuer == issuer)
    if category:
        query = query.filter(Product.category == category)
    if product_type:
        query = query.filter(Product.product_type == product_type)
    if min_score is not None:
        query = query.filter(
            (Product.min_fico_score.is_(None)) | (Product.min_fico_score <= min_score)
        )

    total = query.count()
    products = query.order_by(Product.issuer, Product.product_name).offset(offset).limit(limit).all()

    return ProductListResponse(
        products=[_product_to_response(p) for p in products],
        total=total,
    )


@public_router.get("/recommendations", response_model=RecommendationListResponse)
def list_recommendations(
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
    category: str | None = Query(None),
    issuer: str | None = Query(None),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=50),
) -> RecommendationListResponse:
    """Get personalized product recommendations based on approval likelihood."""
    recs = get_recommendations(user_id, db, category=category, issuer=issuer)

    if recs is None:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INSUFFICIENT_DATA",
                "message": "Add credit score data before viewing recommendations",
            },
        )

    # Paginate
    total = len(recs)
    start = (page - 1) * per_page
    end = start + per_page
    page_recs = recs[start:end]

    return RecommendationListResponse(
        recommendations=[
            ProductRecommendationResponse(
                product=_product_to_response(r.product),
                likelihood=r.approval.likelihood,
                badge=r.approval.badge,
                score_used=r.approval.score_used,
                scoring_model_used=r.approval.scoring_model_used,
                was_fallback=r.approval.was_fallback,
                criteria_breakdown=[
                    CriterionResultResponse(
                        criterion=c.criterion,
                        product_threshold=c.product_threshold,
                        user_value=c.user_value,
                        status=c.status,
                        margin=c.margin,
                    )
                    for c in r.approval.criteria_breakdown
                ],
                special_requirements=[
                    SpecialRequirementResultResponse(
                        requirement_key=s.requirement_key,
                        status=s.status,
                        description=s.description,
                        detail=s.detail,
                    )
                    for s in r.approval.special_requirements
                ],
                disqualifying_factors=r.approval.disqualifying_factors,
            )
            for r in page_recs
        ],
        total=total,
    )


@public_router.post("/{product_id}/apply", response_model=ApplyResponse)
def apply_product(
    product_id: str,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> ApplyResponse:
    """Get affiliate apply URL for a product. Logs click for tracking."""
    product = db.query(Product).filter(
        Product.id == product_id,
        Product.is_active.is_(True),
    ).first()

    if not product or not product.affiliate_url:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "PRODUCT_NOT_FOUND",
                "message": "Product or affiliate link not found",
            },
        )

    clicked_at = datetime.now(timezone.utc).isoformat()
    logger.info(
        "product_apply_click",
        extra={
            "user_id": user_id,
            "product_id": product_id,
            "product_name": product.product_name,
            "issuer": product.issuer,
            "clicked_at": clicked_at,
        },
    )

    return ApplyResponse(
        url=product.affiliate_url,
        product_id=product_id,
        clicked_at=clicked_at,
    )


@public_router.get("/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: str,
    request: Request,
    _user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> ProductResponse:
    """Get a single active product by ID."""
    product = db.query(Product).filter(
        Product.id == product_id,
        Product.is_active.is_(True),
    ).first()

    if not product:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "PRODUCT_NOT_FOUND",
                "message": "Product not found",
            },
        )

    return _product_to_response(product)


# ---------------------------------------------------------------------------
# Admin endpoints
# ---------------------------------------------------------------------------


@admin_router.post("", response_model=ProductAdminResponse, status_code=201)
def create_product(
    body: ProductCreate,
    request: Request,
    _admin_id: str = Depends(get_admin_user_id),
    db: Session = Depends(get_db),
) -> ProductAdminResponse:
    """Create a new product (admin only)."""
    _validate_enums(
        product_type=body.product_type,
        category=body.category,
        data_confidence=body.data_confidence,
        preferred_scoring_model=body.preferred_scoring_model,
        preferred_bureau=body.preferred_bureau,
    )

    coerced = _coerce_enums({
        "product_type": body.product_type,
        "category": body.category,
        "data_confidence": body.data_confidence,
        "preferred_scoring_model": body.preferred_scoring_model,
    })
    product = Product(
        issuer=body.issuer,
        product_name=body.product_name,
        product_type=coerced["product_type"],
        category=coerced["category"],
        data_confidence=coerced["data_confidence"],
        preferred_scoring_model=coerced["preferred_scoring_model"],
        preferred_bureau=body.preferred_bureau,
        min_fico_score=body.min_fico_score,
        min_income=body.min_income,
        max_utilization=body.max_utilization,
        max_dti=body.max_dti,
        min_account_age_months=body.min_account_age_months,
        max_inquiries_12mo=body.max_inquiries_12mo,
        special_requirements=body.special_requirements,
        annual_fee=body.annual_fee,
        signup_bonus_description=body.signup_bonus_description,
        affiliate_url=body.affiliate_url,
        affiliate_commission_cents=body.affiliate_commission_cents,
        is_active=body.is_active,
        last_verified_at=body.last_verified_at,
    )
    db.add(product)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail={
                "error_code": "PRODUCT_ALREADY_EXISTS",
                "message": f"Product '{body.issuer} {body.product_name}' already exists",
            },
        )
    db.refresh(product)

    return _product_to_admin_response(product)


@admin_router.put("/{product_id}", response_model=ProductAdminResponse)
def update_product(
    product_id: str,
    body: ProductUpdate,
    request: Request,
    _admin_id: str = Depends(get_admin_user_id),
    db: Session = Depends(get_db),
) -> ProductAdminResponse:
    """Update a product (admin only). Admin can see inactive products."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "PRODUCT_NOT_FOUND",
                "message": "Product not found",
            },
        )

    updates = body.model_dump(exclude_unset=True)

    # Validate any enum fields being updated
    _validate_enums(
        product_type=updates.get("product_type"),
        category=updates.get("category"),
        data_confidence=updates.get("data_confidence"),
        preferred_scoring_model=updates.get("preferred_scoring_model"),
        preferred_bureau=updates.get("preferred_bureau"),
    )

    _coerce_enums(updates)
    for field, value in updates.items():
        setattr(product, field, value)

    db.commit()
    db.refresh(product)

    return _product_to_admin_response(product)


@admin_router.delete("/{product_id}", status_code=204)
def delete_product(
    product_id: str,
    request: Request,
    _admin_id: str = Depends(get_admin_user_id),
    db: Session = Depends(get_db),
) -> None:
    """Soft-delete a product (sets is_active=False). Admin only."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "PRODUCT_NOT_FOUND",
                "message": "Product not found",
            },
        )

    product.is_active = False
    db.commit()


@admin_router.post("/seed", response_model=SeedResult)
def seed_products(
    request: Request,
    _admin_id: str = Depends(get_admin_user_id),
    db: Session = Depends(get_db),
) -> SeedResult:
    """Bulk import products from data/products_seed.json (admin only).

    Upserts on (issuer, product_name) — existing products are updated,
    new products are created.
    """
    seed_path = Path(__file__).resolve().parent.parent.parent / "data" / "products_seed.json"
    if not seed_path.exists():
        raise HTTPException(
            status_code=500,
            detail={
                "error_code": "SEED_FILE_NOT_FOUND",
                "message": "products_seed.json not found",
            },
        )

    with open(seed_path) as f:
        data = json.load(f)

    # Pre-load existing products in one query to avoid N+1
    existing_rows = db.query(Product).all()
    existing_map: dict[tuple[str, str], Product] = {
        (p.issuer, p.product_name): p for p in existing_rows
    }

    created = 0
    updated = 0
    errors: list[str] = []

    for item in data.get("products", []):
        try:
            # Validate enum fields from seed data
            _validate_enums(
                product_type=item.get("product_type"),
                category=item.get("category"),
                data_confidence=item.get("data_confidence"),
                preferred_scoring_model=item.get("preferred_scoring_model"),
                preferred_bureau=item.get("preferred_bureau"),
            )

            # Parse last_verified_at if present
            last_verified = None
            if item.get("last_verified_at"):
                last_verified = datetime.fromisoformat(
                    item["last_verified_at"].replace("Z", "+00:00")
                )

            field_values = _coerce_enums({
                "product_type": item["product_type"],
                "category": item["category"],
                "data_confidence": item["data_confidence"],
                "preferred_scoring_model": item.get("preferred_scoring_model"),
                "preferred_bureau": item.get("preferred_bureau"),
                "min_fico_score": item.get("min_fico_score"),
                "min_income": item.get("min_income"),
                "max_utilization": item.get("max_utilization"),
                "max_dti": item.get("max_dti"),
                "min_account_age_months": item.get("min_account_age_months"),
                "max_inquiries_12mo": item.get("max_inquiries_12mo"),
                "special_requirements": item.get("special_requirements"),
                "annual_fee": item.get("annual_fee", 0),
                "signup_bonus_description": item.get("signup_bonus_description"),
                "affiliate_url": item.get("affiliate_url"),
                "affiliate_commission_cents": item.get("affiliate_commission_cents"),
                "is_active": item.get("is_active", True),
                "last_verified_at": last_verified,
            })

            key = (item["issuer"], item["product_name"])
            existing = existing_map.get(key)

            if existing:
                for field, value in field_values.items():
                    setattr(existing, field, value)
                updated += 1
            else:
                product = Product(
                    issuer=item["issuer"],
                    product_name=item["product_name"],
                    **field_values,
                )
                db.add(product)
                existing_map[key] = product
                created += 1

        except HTTPException as exc:
            errors.append(f"{item.get('issuer', '?')} {item.get('product_name', '?')}: {exc.detail}")
        except Exception as exc:
            errors.append(f"{item.get('issuer', '?')} {item.get('product_name', '?')}: {exc}")

    db.commit()

    return SeedResult(
        created=created,
        updated=updated,
        total=created + updated,
        errors=errors,
    )
