"use client";

import { useState } from "react";
import { toast } from "sonner";
import type { LetterDetailResponse } from "@/lib/api-client";
import { api } from "@/lib/api-client";
import { formatLetterType } from "@/lib/dispute-states";
import { formatEnumLabel } from "@/lib/format";

interface LetterReviewProps {
  letters: LetterDetailResponse[];
}

/**
 * Letter draft review view.
 * Renders structured sections from the API for in-app review.
 * DOCX/PDF downloads are clearly labeled as the actual mailable letter.
 *
 * Template limitation: The backend DOCX/PDF uses flattened body text
 * (all sections joined). The in-app preview shows structured sections.
 * A note near download buttons makes this clear.
 */
export function LetterReview({ letters }: LetterReviewProps) {
  const [selectedIndex, setSelectedIndex] = useState(letters.length - 1);
  const [downloadingFormat, setDownloadingFormat] = useState<"docx" | "pdf" | null>(null);

  if (letters.length === 0) {
    return (
      <div className="rounded-card bg-white p-6 shadow-lg">
        <h3 className="font-display text-lg font-bold text-navy">
          Letter Drafts
        </h3>
        <p className="mt-3 text-sm text-gray-500">
          No letter drafts have been generated yet.
        </p>
      </div>
    );
  }

  const letter = letters[selectedIndex];
  const content = letter?.content as {
    subject_line?: string;
    sections?: Array<{ section_name: string; content: string }>;
    recipient_info?: { name: string; department?: string; address?: string };
    legal_citations?: string[];
    summary?: string;
  } | null;

  const compliancePassed =
    letter?.status === "compliance_passed" ||
    letter?.status === "exported" ||
    letter?.status === "sent";

  async function handleDownload(letterId: string, format: "docx" | "pdf") {
    setDownloadingFormat(format);
    try {
      const blob =
        format === "docx"
          ? await api.letters.downloadDocx(letterId)
          : await api.letters.downloadPdf(letterId);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `letter.${format}`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 500);
    } catch {
      toast.error("Download failed. Please try again.");
    } finally {
      setDownloadingFormat(null);
    }
  }

  return (
    <div className="rounded-card bg-white p-6 shadow-lg">
      <div className="mb-4 flex items-center justify-between">
        <h3 className="font-display text-lg font-bold text-navy">
          Letter Review
        </h3>

        {/* Version selector */}
        {letters.length > 1 && (
          <select
            value={selectedIndex}
            onChange={(e) => setSelectedIndex(Number(e.target.value))}
            className="rounded-lg border border-gray-300 px-3 py-1.5 text-sm"
            aria-label="Select letter version"
          >
            {letters.map((l, i) => (
              <option key={l.letter_id} value={i}>
                v{l.version} - {formatLetterType(l.letter_type)}
              </option>
            ))}
          </select>
        )}
      </div>

      {/* Status badge */}
      <div className="mb-4">
        <LetterStatusBadge status={letter.status} />
      </div>

      {/* Content sections (in-app structured preview) */}
      {content && compliancePassed ? (
        <div className="space-y-4">
          {content.subject_line && (
            <div className="rounded-lg bg-gray-50 p-4">
              <p className="text-xs font-medium uppercase text-gray-500">
                Subject
              </p>
              <p className="mt-1 text-sm font-semibold text-navy">
                {content.subject_line}
              </p>
            </div>
          )}

          {content.recipient_info && (
            <div className="rounded-lg bg-gray-50 p-4">
              <p className="text-xs font-medium uppercase text-gray-500">
                Recipient
              </p>
              <p className="mt-1 text-sm text-gray-700">
                {content.recipient_info.name}
                {content.recipient_info.department && (
                  <span className="text-gray-500">
                    {" "}
                    - {content.recipient_info.department}
                  </span>
                )}
              </p>
              {content.recipient_info.address && (
                <p className="text-sm text-gray-500">
                  {content.recipient_info.address}
                </p>
              )}
            </div>
          )}

          {content.sections?.map((section, i) => (
            <div key={i} className="border-l-2 border-electric-blue/20 pl-4">
              <p className="text-xs font-medium uppercase text-gray-500">
                {formatEnumLabel(section.section_name)}
              </p>
              <p className="mt-1 text-sm leading-relaxed text-gray-700 whitespace-pre-wrap">
                {section.content}
              </p>
            </div>
          ))}

          {content.legal_citations && content.legal_citations.length > 0 && (
            <div className="rounded-lg bg-blue-50 p-4">
              <p className="text-xs font-medium uppercase text-gray-500">
                Legal Citations
              </p>
              <ul className="mt-1 list-inside list-disc text-sm text-gray-700">
                {content.legal_citations.map((citation, i) => (
                  <li key={i}>{citation}</li>
                ))}
              </ul>
            </div>
          )}

          {content.summary && (
            <div className="rounded-lg bg-gray-50 p-4">
              <p className="text-xs font-medium uppercase text-gray-500">
                Summary
              </p>
              <p className="mt-1 text-sm text-gray-700">{content.summary}</p>
            </div>
          )}
        </div>
      ) : (
        <div className="rounded-lg bg-amber-50 p-4">
          <p className="text-sm text-amber-700">
            {letter.status === "compliance_failed"
              ? "This letter did not pass compliance validation and cannot be viewed."
              : "Letter content is not available until compliance validation passes."}
          </p>
        </div>
      )}

      {/* Download section */}
      {compliancePassed && (
        <div className="mt-6 border-t border-gray-100 pt-4">
          <p className="mb-3 text-xs text-gray-400">
            Downloaded letter formatting may differ from preview. The
            downloaded DOCX/PDF is the actual letter for mailing.
          </p>
          <div className="flex gap-3">
            {letter.docx_path && (
              <button
                onClick={() => handleDownload(letter.letter_id, "docx")}
                disabled={downloadingFormat !== null}
                className="inline-flex items-center gap-2 rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                aria-label="Download DOCX letter"
              >
                {downloadingFormat === "docx" ? <Spinner /> : <DocxIcon />}
                {downloadingFormat === "docx" ? "Downloading..." : "Download DOCX"}
              </button>
            )}
            {letter.pdf_path && (
              <button
                onClick={() => handleDownload(letter.letter_id, "pdf")}
                disabled={downloadingFormat !== null}
                className="inline-flex items-center gap-2 rounded-lg bg-electric-blue px-4 py-2 text-sm font-medium text-white hover:bg-electric-blue-light transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                aria-label="Download PDF letter"
              >
                {downloadingFormat === "pdf" ? <Spinner /> : <PdfIcon />}
                {downloadingFormat === "pdf" ? "Downloading..." : "Download PDF"}
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function LetterStatusBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    draft: "bg-gray-100 text-gray-700",
    compliance_passed: "bg-green-100 text-green-700",
    compliance_failed: "bg-red-100 text-red-700",
    exported: "bg-blue-100 text-blue-700",
    sent: "bg-purple-100 text-purple-700",
  };

  const labels: Record<string, string> = {
    draft: "Draft",
    compliance_passed: "Compliance Passed",
    compliance_failed: "Compliance Failed",
    exported: "Exported",
    sent: "Sent",
  };

  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${styles[status] ?? "bg-gray-100 text-gray-700"}`}
    >
      {labels[status] ?? status}
    </span>
  );
}

function Spinner() {
  return (
    <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
    </svg>
  );
}

function DocxIcon() {
  return (
    <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.5} aria-hidden="true">
      <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m2.25 0H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z" />
    </svg>
  );
}

function PdfIcon() {
  return (
    <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.5} aria-hidden="true">
      <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m.75 12l3 3m0 0l3-3m-3 3v-6m-1.5-9H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z" />
    </svg>
  );
}
