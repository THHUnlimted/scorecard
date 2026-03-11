"use client";

import { getBureauResource } from "@/lib/bureau-resources";

interface HowToFileCardProps {
  bureau: string;
}

export function HowToFileCard({ bureau }: HowToFileCardProps) {
  const resource = getBureauResource(bureau);

  return (
    <div className="rounded-card bg-white p-5 shadow-lg">
      <h3 className="text-sm font-semibold text-navy">How to File</h3>

      {resource ? (
        <>
          <ol className="mt-3 space-y-2">
            <li className="flex gap-2 text-xs text-gray-600">
              <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-electric-blue text-[10px] font-bold text-white">
                1
              </span>
              Download your dispute letter from the section above
            </li>
            <li className="flex gap-2 text-xs text-gray-600">
              <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-electric-blue text-[10px] font-bold text-white">
                2
              </span>
              <span>
                Visit the{" "}
                <a
                  href={resource.onlinePortalUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="font-medium text-electric-blue underline"
                >
                  {resource.displayName} dispute portal
                </a>{" "}
                to submit your dispute online, or mail your letter to:{" "}
                <span className="text-gray-500">{resource.mailingAddress}</span>
              </span>
            </li>
            <li className="flex gap-2 text-xs text-gray-600">
              <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-electric-blue text-[10px] font-bold text-white">
                3
              </span>
              Return here to track your dispute progress and next steps
            </li>
          </ol>
        </>
      ) : (
        <p className="mt-2 text-xs text-gray-500">
          Download your dispute letter and submit it to the relevant credit
          bureau. You can file online through the bureau&apos;s dispute portal or
          send your letter by certified mail. Return here to track progress.
        </p>
      )}
    </div>
  );
}
