"use client";

import { useState, useRef, useEffect } from "react";
import Image from "next/image";
import { useTheme } from "@/contexts/ThemeContext";
import MessageBubble from "./MessageBubble";
import SourceCard from "./SourceCard";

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

interface RAGResponse {
  response: string;
  sources: Source[];
  query: string;
  mode: string;
}

interface Message {
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
  mode?: string;
}

interface CollectionInfo {
  name: string;
  vectors_count: number;
  points_count: number;
}

interface ListCollectionsResponse {
  collections: CollectionInfo[];
  total: number;
}

export default function ChatInterface() {
  const { theme, toggleTheme } = useTheme();
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [collectionName, setCollectionName] = useState("test");
  const [useAgent, setUseAgent] = useState(true);
  const [collections, setCollections] = useState<CollectionInfo[]>([]);
  const [loadingCollections, setLoadingCollections] = useState(true);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Fetch collections on mount
  useEffect(() => {
    const fetchCollections = async () => {
      try {
        const response = await fetch("http://localhost:8000/api/collections");
        if (response.ok) {
          const data: ListCollectionsResponse = await response.json();
          setCollections(data.collections);
          
          // Set the first collection as default if available and current is "test"
          if (data.collections.length > 0 && collectionName === "test") {
            const testCollection = data.collections.find(c => c.name === "test");
            if (testCollection) {
              setCollectionName("test");
            } else {
              setCollectionName(data.collections[0].name);
            }
          }
        }
      } catch (error) {
        console.error("Error fetching collections:", error);
      } finally {
        setLoadingCollections(false);
      }
    };

    fetchCollections();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputValue.trim() || isLoading) return;

    const userMessage: Message = {
      role: "user",
      content: inputValue,
    };

    setMessages((prev) => [...prev, userMessage]);
    setInputValue("");
    setIsLoading(true);

    try {
      const response = await fetch("http://localhost:8000/api/query", {
        method: "POST",
        headers: {
          "Accept": "application/json",
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          query: inputValue,
          collection_name: collectionName,
          use_agent: useAgent,
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data: RAGResponse = await response.json();

      const assistantMessage: Message = {
        role: "assistant",
        content: data.response,
        sources: data.sources,
        mode: data.mode,
      };

      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error) {
      console.error("Error fetching response:", error);
      const errorMessage: Message = {
        role: "assistant",
        content: "Sorry, there was an error processing your request. Please make sure the backend server is running at http://localhost:8000",
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const suggestedQuestions = [
    "When was TDCX company founded?",
    "What services does TDCX provide?",
    "Tell me about TDCX's recent developments",
    "Where does TDCX operate globally?",
  ];

  return (
    <div className="flex flex-col h-screen theme-transition" style={{ background: 'var(--background)' }}>
      {/* Header */}
      <header className="theme-transition px-6 py-4 flex items-center justify-between" style={{ borderBottom: '1px solid var(--border)', background: 'var(--background)' }}>
        <div className="flex items-center gap-3">
          <Image
            src="/images/tdcxLogo.png"
            alt="TDCX Logo"
            width={80}
            height={32}
            className="object-contain"
          />
          <div>
            <h1 className="text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>BYOD</h1>
            <p 
              className="text-sm font-medium bg-gradient-to-r from-[#E31E24] via-[#F37021] to-[#FBB040] bg-clip-text text-transparent"
            >
              Powered by TDCX
            </p>
          </div>
        </div>

        {/* Settings */}
        <div className="flex items-center gap-4">
          {/* Theme Toggle */}
          <button
            onClick={toggleTheme}
            className="p-2 rounded-lg theme-transition hover:opacity-80"
            style={{ background: 'var(--card-bg)', border: '1px solid var(--border)' }}
            aria-label="Toggle theme"
          >
            {theme === "dark" ? (
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="currentColor"
                className="w-5 h-5"
                style={{ color: 'var(--text-secondary)' }}
              >
                <path d="M12 2.25a.75.75 0 01.75.75v2.25a.75.75 0 01-1.5 0V3a.75.75 0 01.75-.75zM7.5 12a4.5 4.5 0 119 0 4.5 4.5 0 01-9 0zM18.894 6.166a.75.75 0 00-1.06-1.06l-1.591 1.59a.75.75 0 101.06 1.061l1.591-1.59zM21.75 12a.75.75 0 01-.75.75h-2.25a.75.75 0 010-1.5H21a.75.75 0 01.75.75zM17.834 18.894a.75.75 0 001.06-1.06l-1.59-1.591a.75.75 0 10-1.061 1.06l1.59 1.591zM12 18a.75.75 0 01.75.75V21a.75.75 0 01-1.5 0v-2.25A.75.75 0 0112 18zM7.758 17.303a.75.75 0 00-1.061-1.06l-1.591 1.59a.75.75 0 001.06 1.061l1.591-1.59zM6 12a.75.75 0 01-.75.75H3a.75.75 0 010-1.5h2.25A.75.75 0 016 12zM6.697 7.757a.75.75 0 001.06-1.06l-1.59-1.591a.75.75 0 00-1.061 1.06l1.59 1.591z" />
              </svg>
            ) : (
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="currentColor"
                className="w-5 h-5"
                style={{ color: 'var(--text-secondary)' }}
              >
                <path fillRule="evenodd" d="M9.528 1.718a.75.75 0 01.162.819A8.97 8.97 0 009 6a9 9 0 009 9 8.97 8.97 0 003.463-.69.75.75 0 01.981.98 10.503 10.503 0 01-9.694 6.46c-5.799 0-10.5-4.701-10.5-10.5 0-4.368 2.667-8.112 6.46-9.694a.75.75 0 01.818.162z" clipRule="evenodd" />
              </svg>
            )}
          </button>
          <div className="flex items-center gap-2">
            <label className="text-sm" style={{ color: 'var(--text-secondary)' }}>Collection:</label>
            <div className="relative">
              <select
                value={collectionName}
                onChange={(e) => setCollectionName(e.target.value)}
                disabled={loadingCollections}
                className="theme-transition rounded px-3 py-1.5 pr-8 text-sm focus:outline-none focus:border-blue-500 appearance-none cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed min-w-[150px]"
                style={{ 
                  background: 'var(--card-bg)', 
                  border: '1px solid var(--border)', 
                  color: 'var(--text-primary)' 
                }}
              >
                {loadingCollections ? (
                  <option value="">Loading...</option>
                ) : collections.length === 0 ? (
                  <option value="">No collections</option>
                ) : (
                  collections.map((collection) => (
                    <option key={collection.name} value={collection.name}>
                      {collection.name.charAt(0).toUpperCase() + collection.name.slice(1).toLowerCase()}
                    </option>
                  ))
                )}
              </select>
              <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center px-2" style={{ color: 'var(--text-secondary)' }}>
                <svg
                  className="h-4 w-4"
                  xmlns="http://www.w3.org/2000/svg"
                  viewBox="0 0 20 20"
                  fill="currentColor"
                >
                  <path
                    fillRule="evenodd"
                    d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z"
                    clipRule="evenodd"
                  />
                </svg>
              </div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <label className="text-sm" style={{ color: 'var(--text-secondary)' }}>Use Agent:</label>
            <button
              onClick={() => setUseAgent(!useAgent)}
              className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                useAgent ? "bg-blue-600" : "bg-gray-600"
              }`}
            >
              <span
                className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                  useAgent ? "translate-x-6" : "translate-x-1"
                }`}
              />
            </button>
          </div>
        </div>
      </header>

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto px-6 py-8">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full">
            <div className="mb-8 text-center">
              <h2 className="text-3xl font-bold mb-3 bg-gradient-to-r from-[#E31E24] via-[#F37021] to-[#FBB040] bg-clip-text text-transparent">
                Hello there!
              </h2>
              <p className="text-lg" style={{ color: 'var(--text-secondary)' }}>How can I help you today?</p>
            </div>

            <div className="grid grid-cols-2 gap-3 max-w-3xl w-full">
              {suggestedQuestions.map((question, index) => (
                <button
                  key={index}
                  onClick={() => setInputValue(question)}
                  className="theme-transition rounded-lg px-4 py-3 text-left text-sm"
                  style={{ 
                    background: 'var(--card-bg)', 
                    border: '1px solid var(--border)', 
                    color: 'var(--text-secondary)' 
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.background = 'var(--hover)';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.background = 'var(--card-bg)';
                  }}
                >
                  {question}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="max-w-4xl mx-auto space-y-6">
            {messages.map((message, index) => (
              <MessageBubble key={index} message={message} />
            ))}
            {isLoading && (
              <div className="flex items-center gap-2" style={{ color: 'var(--text-secondary)' }}>
                <div className="w-2 h-2 rounded-full animate-bounce" style={{ background: 'var(--text-secondary)', animationDelay: "0ms" }} />
                <div className="w-2 h-2 rounded-full animate-bounce" style={{ background: 'var(--text-secondary)', animationDelay: "150ms" }} />
                <div className="w-2 h-2 rounded-full animate-bounce" style={{ background: 'var(--text-secondary)', animationDelay: "300ms" }} />
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Input Area */}
      <div className="theme-transition px-6 py-4" style={{ borderTop: '1px solid var(--border)', background: 'var(--background)' }}>
        <form onSubmit={handleSubmit} className="max-w-4xl mx-auto">
          <div className="relative">
            <input
              type="text"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              placeholder="Send a message..."
              disabled={isLoading}
              className="w-full theme-transition rounded-lg px-4 py-3 pr-12 focus:outline-none focus:border-blue-500 disabled:opacity-50"
              style={{ 
                background: 'var(--card-bg)', 
                border: '1px solid var(--border)', 
                color: 'var(--text-primary)' 
              }}
            />
            <button
              type="submit"
              disabled={isLoading || !inputValue.trim()}
              className="absolute right-2 top-1/2 -translate-y-1/2 p-2 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              style={{ color: 'var(--text-secondary)' }}
              onMouseEnter={(e) => {
                if (!isLoading && inputValue.trim()) {
                  e.currentTarget.style.color = 'var(--text-primary)';
                }
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.color = 'var(--text-secondary)';
              }}
            >
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="currentColor"
                className="w-5 h-5"
              >
                <path d="M3.478 2.405a.75.75 0 00-.926.94l2.432 7.905H13.5a.75.75 0 010 1.5H4.984l-2.432 7.905a.75.75 0 00.926.94 60.519 60.519 0 0018.445-8.986.75.75 0 000-1.218A60.517 60.517 0 003.478 2.405z" />
              </svg>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

