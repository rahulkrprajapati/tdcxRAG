"use client";

import { useState } from "react";

interface Source {
  text: string;
  score: number;
  metadata: {
    source: string;
    filename: string;
    status: string;
    processing_time: number;
    header_path: string;
  };
}

interface SourceCardProps {
  source: Source;
  index: number;
}

export default function SourceCard({ source, index }: SourceCardProps) {
  const [isExpanded, setIsExpanded] = useState(false);

  const getScoreColor = (score: number) => {
    if (score >= 0.5) return "text-green-400";
    if (score >= 0.3) return "text-yellow-400";
    return "text-orange-400";
  };

  const getScoreLabel = (score: number) => {
    if (score >= 0.5) return "High";
    if (score >= 0.3) return "Medium";
    return "Low";
  };

  return (
    <div className="bg-[#151515] border border-[#2a2a2a] rounded-lg overflow-hidden hover:border-[#3a3a3a] transition-colors">
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full px-4 py-3 flex items-center justify-between gap-3 text-left"
      >
        <div className="flex items-center gap-3 flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="text-xs font-mono text-gray-500">#{index + 1}</span>
            <div className="flex items-center gap-1.5">
              <div className="w-1.5 h-1.5 rounded-full bg-blue-500" />
              <span className={`text-xs font-medium ${getScoreColor(source.score)}`}>
                {(source.score * 100).toFixed(1)}%
              </span>
              <span className="text-xs text-gray-500">({getScoreLabel(source.score)} Relevance)</span>
            </div>
          </div>
        </div>

        <svg
          xmlns="http://www.w3.org/2000/svg"
          viewBox="0 0 20 20"
          fill="currentColor"
          className={`w-5 h-5 text-gray-400 transition-transform ${
            isExpanded ? "rotate-180" : ""
          }`}
        >
          <path
            fillRule="evenodd"
            d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z"
            clipRule="evenodd"
          />
        </svg>
      </button>

      {isExpanded && (
        <div className="px-4 pb-4 border-t border-[#2a2a2a] pt-3 space-y-3">
          <div className="prose prose-invert prose-sm max-w-none">
            <p className="text-gray-300 text-sm leading-relaxed whitespace-pre-wrap">
              {source.text}
            </p>
          </div>

          <div className="pt-3 border-t border-[#2a2a2a] space-y-2">
            <div className="text-xs text-gray-400">
              <span className="font-medium text-gray-300">Source:</span>{" "}
              <a
                href={source.metadata.source}
                target="_blank"
                rel="noopener noreferrer"
                className="text-blue-400 hover:text-blue-300 underline"
              >
                {source.metadata.filename || source.metadata.source}
              </a>
            </div>

            {source.metadata.header_path && source.metadata.header_path !== "/" && (
              <div className="text-xs text-gray-400">
                <span className="font-medium text-gray-300">Section:</span>{" "}
                <span className="text-gray-400">{source.metadata.header_path}</span>
              </div>
            )}

            <div className="flex items-center gap-4 text-xs">
              <div>
                <span className="font-medium text-gray-300">Status:</span>{" "}
                <span
                  className={`${
                    source.metadata.status === "success"
                      ? "text-green-400"
                      : "text-red-400"
                  }`}
                >
                  {source.metadata.status}
                </span>
              </div>
              <div>
                <span className="font-medium text-gray-300">Processing Time:</span>{" "}
                <span className="text-gray-400">
                  {source.metadata.processing_time.toFixed(2)}s
                </span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

