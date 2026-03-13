import { describe, it, expect, vi, beforeEach } from "vitest";
import { screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { renderWithProviders } from "@/test/test-utils";
import { ReportUpload } from "../report-upload";

// ─── Mocks ──────────────────────────────────────────────────────

const mockMutate = vi.fn();
let mockIsPending = false;
let mockIsError = false;
let mockError: Error | null = null;

vi.mock("@/hooks/use-report-import", () => ({
  useUploadReport: vi.fn(() => ({
    mutate: mockMutate,
    isPending: mockIsPending,
    isError: mockIsError,
    error: mockError,
  })),
}));

describe("ReportUpload", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockIsPending = false;
    mockIsError = false;
    mockError = null;
  });

  it("renders upload zone in idle state", () => {
    renderWithProviders(<ReportUpload />);

    expect(screen.getByText("Import Credit Report")).toBeInTheDocument();
    expect(screen.getByText(/Tap to upload/)).toBeInTheDocument();
    expect(screen.getByText("PDF only, up to 20MB")).toBeInTheDocument();
  });

  it("renders upload description text", () => {
    renderWithProviders(<ReportUpload />);

    expect(
      screen.getByText(/Upload your credit report from Equifax/)
    ).toBeInTheDocument();
  });

  it("has accessible upload button", () => {
    renderWithProviders(<ReportUpload />);

    const dropZone = screen.getByRole("button", {
      name: "Upload credit report PDF",
    });
    expect(dropZone).toBeInTheDocument();
  });

  it("rejects non-PDF files with client error", () => {
    renderWithProviders(<ReportUpload />);

    const fileInput = document.querySelector(
      'input[type="file"]'
    ) as HTMLInputElement;
    expect(fileInput).toBeTruthy();

    const textFile = new File(["hello"], "report.txt", {
      type: "text/plain",
    });

    // Use fireEvent.change to bypass the accept attribute filtering
    // that userEvent.upload enforces in the test environment
    fireEvent.change(fileInput, { target: { files: [textFile] } });

    expect(screen.getByText("Only PDF files are accepted")).toBeInTheDocument();
    expect(mockMutate).not.toHaveBeenCalled();
  });

  it("accepts valid PDF file and calls mutate", async () => {
    const user = userEvent.setup();
    renderWithProviders(<ReportUpload />);

    const fileInput = document.querySelector(
      'input[type="file"]'
    ) as HTMLInputElement;

    const pdfFile = new File(["fake pdf content"], "report.pdf", {
      type: "application/pdf",
    });

    await user.upload(fileInput, pdfFile);

    expect(mockMutate).toHaveBeenCalledTimes(1);
    expect(mockMutate.mock.calls[0][0]).toBe(pdfFile);
  });

  it("shows spinner during upload", () => {
    mockIsPending = true;
    renderWithProviders(<ReportUpload />);

    expect(screen.getByText("Processing report...")).toBeInTheDocument();
    expect(screen.queryByText(/Tap to upload/)).not.toBeInTheDocument();
  });

  it("shows server error with retry button", () => {
    mockIsError = true;
    mockError = new Error("Server error occurred");
    renderWithProviders(<ReportUpload />);

    expect(screen.getByText("Server error occurred")).toBeInTheDocument();
    expect(screen.getByText("Retry")).toBeInTheDocument();
  });

  it("shows success summary when import completes", async () => {
    // Simulate the mutation calling onSuccess
    mockMutate.mockImplementation((file: File, options?: { onSuccess?: (data: unknown) => void }) => {
      options?.onSuccess?.({
        id: "import-1",
        bureau: "equifax",
        status: "completed",
        file_name: "report.pdf",
        accounts_found: 3,
        accounts_created: 2,
        accounts_updated: 1,
        scores_found: 1,
        scores_created: 1,
        error_message: null,
        parse_warnings: [],
        import_summary: null,
        created_at: "2026-01-15T00:00:00",
      });
    });

    const user = userEvent.setup();
    renderWithProviders(<ReportUpload />);

    const fileInput = document.querySelector(
      'input[type="file"]'
    ) as HTMLInputElement;

    const pdfFile = new File(["fake pdf content"], "report.pdf", {
      type: "application/pdf",
    });

    await user.upload(fileInput, pdfFile);

    await waitFor(() => {
      expect(
        screen.getByText("Equifax report imported")
      ).toBeInTheDocument();
    });
    expect(screen.getByText(/2 new accounts added/)).toBeInTheDocument();
    expect(screen.getByText(/1 account updated/)).toBeInTheDocument();
    expect(screen.getByText(/1 credit score recorded/)).toBeInTheDocument();
  });

  it("shows 'no new data' message for duplicate import", async () => {
    mockMutate.mockImplementation((file: File, options?: { onSuccess?: (data: unknown) => void }) => {
      options?.onSuccess?.({
        id: "import-2",
        bureau: "transunion",
        status: "completed",
        file_name: "report.pdf",
        accounts_found: 2,
        accounts_created: 0,
        accounts_updated: 0,
        scores_found: 1,
        scores_created: 0,
        error_message: null,
        parse_warnings: [],
        import_summary: null,
        created_at: "2026-01-15T00:00:00",
      });
    });

    const user = userEvent.setup();
    renderWithProviders(<ReportUpload />);

    const fileInput = document.querySelector(
      'input[type="file"]'
    ) as HTMLInputElement;

    const pdfFile = new File(["fake pdf"], "report.pdf", {
      type: "application/pdf",
    });

    await user.upload(fileInput, pdfFile);

    await waitFor(() => {
      expect(
        screen.getByText(/No new data found/)
      ).toBeInTheDocument();
    });
  });

  it("shows parse warnings count", async () => {
    mockMutate.mockImplementation((file: File, options?: { onSuccess?: (data: unknown) => void }) => {
      options?.onSuccess?.({
        id: "import-3",
        bureau: "experian",
        status: "completed",
        file_name: "report.pdf",
        accounts_found: 1,
        accounts_created: 1,
        accounts_updated: 0,
        scores_found: 0,
        scores_created: 0,
        error_message: null,
        parse_warnings: ["Score section not found", "Some fields missing"],
        import_summary: null,
        created_at: "2026-01-15T00:00:00",
      });
    });

    const user = userEvent.setup();
    renderWithProviders(<ReportUpload />);

    const fileInput = document.querySelector(
      'input[type="file"]'
    ) as HTMLInputElement;

    const pdfFile = new File(["fake pdf"], "report.pdf", {
      type: "application/pdf",
    });

    await user.upload(fileInput, pdfFile);

    await waitFor(() => {
      expect(
        screen.getByText(/2 warnings during parsing/)
      ).toBeInTheDocument();
    });
  });
});
