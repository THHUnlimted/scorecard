"""Product catalog seeding service.

Extracted from the admin seed endpoint so that auto-seed at startup
and the admin API can share the same logic.
"""

import json
import logging
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.product import Product
from app.schemas.products import ProductCreate, SeedResult

logger = logging.getLogger(__name__)

SEED_FILE = Path(__file__).resolve().parent.parent.parent / "data" / "products_seed.json"


def seed_products(db: Session, *, force: bool = False) -> SeedResult:
    """Seed the products table from data/products_seed.json.

    Args:
        db: SQLAlchemy session (no RLS — products are shared data).
        force: If False and products exist, skip with zero counts.
               If True, upsert regardless.

    Returns:
        SeedResult with created/updated/total/errors counts.
    """
    if not force:
        existing_count = db.query(Product).count()
        if existing_count > 0:
            logger.info(
                "Products table has %d rows — skipping auto-seed (use force=True to override)",
                existing_count,
            )
            return SeedResult(created=0, updated=0, total=0, errors=[])

    if not SEED_FILE.exists():
        logger.error("Seed file not found: %s", SEED_FILE)
        return SeedResult(created=0, updated=0, total=0, errors=["products_seed.json not found"])

    with open(SEED_FILE) as f:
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
            # Validate enum fields via ProductCreate schema (uses coerce_enum)
            ProductCreate(
                issuer=item["issuer"],
                product_name=item["product_name"],
                product_type=item["product_type"],
                category=item["category"],
                data_confidence=item["data_confidence"],
                preferred_scoring_model=item.get("preferred_scoring_model"),
                preferred_bureau=item.get("preferred_bureau"),
            )

            # Parse last_verified_at if present
            last_verified = None
            if item.get("last_verified_at"):
                last_verified = datetime.fromisoformat(
                    item["last_verified_at"].replace("Z", "+00:00")
                )

            field_values = {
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
            }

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

        except Exception as exc:
            errors.append(f"{item.get('issuer', '?')} {item.get('product_name', '?')}: {exc}")

    db.commit()

    return SeedResult(
        created=created,
        updated=updated,
        total=created + updated,
        errors=errors,
    )
