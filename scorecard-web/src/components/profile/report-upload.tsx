"use client";

import { useCallback, useRef, useState } from "react";
import { useUploadReport } from "@/hooks/use-report-import";
import type { ReportImportResponse } from "@/lib/api-client";

const MAX_SIZE_MB = 20;
const MAX_SIZE_BYTES = MAX_SIZE_MB * 1024 * 1024;

// ─── Sub-components ────────────────────────────────────────────

function UploadIcon({ className }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
      strokeWidth={1.5}
      stroke="currentColor"
      className={className}
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5m-13.5-9L12 3m0 0 4.5 4.5M12 3v13.5"
      />
    </svg>
  );
}

function CheckCircleIcon({ className }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
      strokeWidth={1.5}
      stroke="currentColor"
      className={className}
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M9 12.75 11.25 15 15 9.75M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z"
      />
    </svg>
  );
}

function Spinner() {
  return (
    <svg
      className="animate-spin h-5 w-5 text-teal-600"
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
    >
      <circle
        className="opacity-25"
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        strokeWidth="4"
      />
      <path
        className="opacity-75"
        fill="currentColor"
        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
      />
    </svg>
  );
}

function ImportSummaryCard({ data }: { data: ReportImportResponse }) {
  const bureau = data.bureau
    ? data.bureau.charAt(0).toUpperCase() + data.bureau.slice(1)
    : "Unknown";

  return (
    <div className="flex items-start gap-3 p-3 bg-teal-50 rounded-xl border border-teal-100">
      <CheckCircleIcon className="w-5 h-5 text-teal-600 mt-0.5 flex-shrink-0" />
      <div className="min-w-0 flex-1 text-sm">
        <p className="font-semibold text-teal-900">{bureau} report imported</p>
        <div className="mt-1 text-teal-700 space-y-0.5">
          {data.accounts_created > 0 && (
            <p>
              {data.accounts_created} new account
              {data.accounts_created > 1 ? "s" : ""} added
            </p>
          )}
          {data.accounts_updated > 0 && (
            <p>
              {data.accounts_updated} account
              {data.accounts_updated > 1 ? "s" : ""} updated
            </p>
          )}
          {data.scores_created > 0 && (
            <p>
              {data.scores_created} credit score
              {data.scores_created > 1 ? "s" : ""} recorded
            </p>
          )}
          {data.accounts_created === 0 &&
            data.accounts_updated === 0 &&
            data.scores_created === 0 && (
              <p>No new data found — report may be a duplicate</p>
            )}
        </div>
        {data.parse_warnings.length > 0 && (
          <p className="mt-1.5 text-xs text-amber-700">
            {data.parse_warnings.length} warning
            {data.parse_warnings.length > 1 ? "s" : ""} during parsing
          </p>
        )}
      </div>
    </div>
  );
}

// ─── Main component ─────────────────────────────────────────────

export function ReportUpload() {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [dragActive, setDragActive] = useState(false);
  const [clientError, setClientError] = useState<string | null>(null);
  const [lastImport, setLastImport] = useState<ReportImportResponse | null>(
    null
  );

  const upload = useUploadReport();
  const { mutate: uploadMutate } = upload;

  const validateAndUpload = useCallback(
    (file: File) => {
      setClientError(null);
      setLastImport(null);

      // Client-side validation
      if (file.type !== "application/pdf") {
        setClientError("Only PDF files are accepted");
        return;
      }
      if (file.size > MAX_SIZE_BYTES) {
        setClientError(`File too large (max ${MAX_SIZE_MB}MB)`);
        return;
      }

      uploadMutate(file, {
        onSuccess: (data) => setLastImport(data),
      });
    },
    [uploadMutate]
  );

  const handleFileChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) validateAndUpload(file);
      // Reset input so re-selecting the same file triggers onChange
      if (fileInputRef.current) fileInputRef.current.value = "";
    },
    [validateAndUpload]
  );

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragActive(false);
      const file = e.dataTransfer.files?.[0];
      if (file) validateAndUpload(file);
    },
    [validateAndUpload]
  );

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(false);
  }, []);

  const isUploading = upload.isPending;

  return (
    <div id="import" className="bg-white rounded-[18px] shadow-sm border border-black/[0.04] p-5">
      <h3 className="font-display font-[800] text-[15px] text-navy mb-3">
        Import Credit Report
      </h3>

      {/* Drop zone */}
      <div
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={() => !isUploading && fileInputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            if (!isUploading) fileInputRef.current?.click();
          }
        }}
        aria-label="Upload credit report PDF"
        className={`
          relative flex flex-col items-center justify-center gap-2 px-4 py-6
          rounded-xl border-2 border-dashed transition-all cursor-pointer
          ${
            dragActive
              ? "border-teal-400 bg-teal-50"
              : "border-gray-200 hover:border-teal-300 hover:bg-gray-50"
          }
          ${isUploading ? "pointer-events-none opacity-60" : ""}
        `}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,application/pdf"
          onChange={handleFileChange}
          className="hidden"
          aria-hidden="true"
        />

        {isUploading ? (
          <>
            <Spinner />
            <p className="text-sm text-gray-600">Processing report...</p>
          </>
        ) : (
          <>
            <UploadIcon className="w-8 h-8 text-gray-400" />
            <p className="text-sm text-gray-600 text-center">
              <span className="font-medium text-teal-700">
                Tap to upload
              </span>{" "}
              or drag & drop
            </p>
            <p className="text-xs text-gray-400">
              PDF only, up to {MAX_SIZE_MB}MB
            </p>
          </>
        )}
      </div>

      {/* Client-side error */}
      {clientError && (
        <p className="mt-2 text-sm text-red-600" role="alert">
          {clientError}
        </p>
      )}

      {/* Server error */}
      {upload.isError && !clientError && (
        <div className="mt-2 flex items-center gap-2">
          <p className="text-sm text-red-600 flex-1" role="alert">
            {upload.error?.message ?? "Upload failed"}
          </p>
          <button
            onClick={() => fileInputRef.current?.click()}
            className="text-sm font-medium text-teal-700 hover:text-teal-800"
          >
            Retry
          </button>
        </div>
      )}

      {/* Success summary */}
      {lastImport && !isUploading && (
        <div className="mt-3">
          <ImportSummaryCard data={lastImport} />
        </div>
      )}

      <p className="mt-3 text-xs text-gray-400 leading-relaxed">
        Upload your credit report from Equifax, TransUnion, or Experian.
        Your data is processed securely and never shared.
      </p>
    </div>
  );
}
