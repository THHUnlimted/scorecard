"use client";

import { useClerk, useUser } from "@clerk/nextjs";
import Image from "next/image";

export function AccountHeader() {
  const { user } = useUser();
  const { signOut } = useClerk();

  return (
    <div className="bg-white rounded-[18px] shadow-sm border border-black/[0.04] p-5 flex items-center gap-4">
      {user?.imageUrl && (
        <Image
          src={user.imageUrl}
          alt=""
          width={48}
          height={48}
          unoptimized
          className="w-12 h-12 rounded-full"
        />
      )}
      <div className="min-w-0 flex-1">
        <p className="font-display font-[800] text-[17px] text-navy truncate">
          {user?.fullName ?? "Account"}
        </p>
        <p className="text-sm text-gray-500 truncate">
          {user?.primaryEmailAddress?.emailAddress}
        </p>
      </div>
      <button
        onClick={() => signOut({ redirectUrl: "/" })}
        className="flex-shrink-0 p-2.5 rounded-full text-red-500 hover:bg-red-50 active:scale-95 transition-all"
        aria-label="Sign out"
      >
        <svg
          xmlns="http://www.w3.org/2000/svg"
          fill="none"
          viewBox="0 0 24 24"
          strokeWidth={1.5}
          stroke="currentColor"
          className="w-5 h-5"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M15.75 9V5.25A2.25 2.25 0 0 0 13.5 3h-6a2.25 2.25 0 0 0-2.25 2.25v13.5A2.25 2.25 0 0 0 7.5 21h6a2.25 2.25 0 0 0 2.25-2.25V15m3 0 3-3m0 0-3-3m3 3H9"
          />
        </svg>
      </button>
    </div>
  );
}
