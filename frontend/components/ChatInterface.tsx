import React, { useState, useRef, useEffect, useCallback } from 'react';
import { ChatMessage } from '../types';
import { BotIcon, SendIcon } from './icons';

interface ChatInterfaceProps {
  messages: ChatMessage[];
  onSendMessage: (message: string) => Promise<void>;
  isLoading: boolean;
  isSchedulingMode: boolean;
}

// Helper to format timestamp
const formatTime = (date: Date): string => {
  return new Intl.DateTimeFormat('en-US', {
    hour: 'numeric',
    minute: '2-digit',
    hour12: true,
  }).format(date);
};

const ChatInterface: React.FC<ChatInterfaceProps> = ({
  messages,
  onSendMessage,
  isLoading,
  isSchedulingMode
}) => {
  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const messagesContainerRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom when new messages arrive
  const scrollToBottom = useCallback(() => {
    if (messagesContainerRef.current) {
      messagesContainerRef.current.scrollTop = messagesContainerRef.current.scrollHeight;
    }
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, scrollToBottom]);

  // Auto-resize textarea based on content
  const adjustTextareaHeight = useCallback(() => {
    const textarea = textareaRef.current;
    if (textarea) {
      textarea.style.height = 'auto';
      const maxHeight = 150; // Max height before scrolling
      textarea.style.height = `${Math.min(textarea.scrollHeight, maxHeight)}px`;
    }
  }, []);

  useEffect(() => {
    adjustTextareaHeight();
  }, [input, adjustTextareaHeight]);

  // Keep focus when loading toggles off (after bot replies)
  useEffect(() => {
    if (!isLoading) textareaRef.current?.focus();
  }, [isLoading]);

  // Focus on mount
  useEffect(() => {
    textareaRef.current?.focus();
  }, []);

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (input.trim() && !isLoading) {
      const message = input.trim();
      setInput('');
      // Reset textarea height
      if (textareaRef.current) {
        textareaRef.current.style.height = 'auto';
      }
      await onSendMessage(message);
      textareaRef.current?.focus();
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    // Send on Enter, new line on Shift+Enter
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage(e);
    }
  };

  return (
    <div className="flex flex-col h-full bg-gradient-to-b from-slate-50 to-white rounded-2xl shadow-xl border border-slate-200/60 overflow-hidden">
      {/* Header */}
      <div className="flex-shrink-0 px-6 py-4 bg-white/80 backdrop-blur-sm border-b border-slate-200/60">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/25">
            <BotIcon className="w-5 h-5 text-white" />
          </div>
          <div>
            <h2 className="text-lg font-semibold text-slate-800">Scheduling Assistant</h2>
            <p className="text-xs text-slate-500">
              {isSchedulingMode
                ? 'Ready to help with your scheduling requests'
                : 'Please follow the prompts to get started'}
            </p>
          </div>
        </div>
      </div>

      {/* Messages Area */}
      <div
        ref={messagesContainerRef}
        className="flex-1 overflow-y-auto px-6 py-6 space-y-4 scroll-smooth"
        style={{ scrollBehavior: 'smooth' }}
      >
        {messages.map((message) => (
          <div
            key={message.id}
            className={`flex ${message.sender === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            {/* AI Message */}
            {message.sender === 'system' && (
              <div className="flex items-end gap-2.5 max-w-[80%]">
                <div className="flex-shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-md">
                  <BotIcon className="w-4 h-4 text-white" />
                </div>
                <div className="flex flex-col">
                  <div className="px-4 py-3 bg-white rounded-2xl rounded-bl-md shadow-sm border border-slate-100">
                    <p className="text-sm text-slate-700 leading-relaxed whitespace-pre-wrap">
                      {message.text}
                    </p>
                  </div>
                  <span className="text-[10px] text-slate-400 mt-1 ml-1">
                    {formatTime(message.timestamp)}
                  </span>
                </div>
              </div>
            )}

            {/* User Message */}
            {message.sender === 'user' && (
              <div className="flex flex-col items-end max-w-[80%]">
                <div className="px-4 py-3 bg-gradient-to-r from-indigo-500 to-indigo-600 rounded-2xl rounded-br-md shadow-md shadow-indigo-500/20">
                  <p className="text-sm text-white leading-relaxed whitespace-pre-wrap">
                    {message.text}
                  </p>
                </div>
                <span className="text-[10px] text-slate-400 mt-1 mr-1">
                  {formatTime(message.timestamp)}
                </span>
              </div>
            )}
          </div>
        ))}

        {/* Loading Indicator */}
        {isLoading && (
          <div className="flex justify-start">
            <div className="flex items-end gap-2.5">
              <div className="flex-shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-md">
                <BotIcon className="w-4 h-4 text-white" />
              </div>
              <div className="px-4 py-3 bg-white rounded-2xl rounded-bl-md shadow-sm border border-slate-100">
                <div className="flex items-center gap-1.5">
                  <div className="w-2 h-2 bg-indigo-400 rounded-full animate-bounce [animation-delay:-0.3s]"></div>
                  <div className="w-2 h-2 bg-indigo-400 rounded-full animate-bounce [animation-delay:-0.15s]"></div>
                  <div className="w-2 h-2 bg-indigo-400 rounded-full animate-bounce"></div>
                </div>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div className="flex-shrink-0 px-4 py-4 bg-white/80 backdrop-blur-sm border-t border-slate-200/60">
        <form onSubmit={handleSendMessage} className="flex items-end gap-3">
          <div className="flex-1 relative">
            <textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={isSchedulingMode
                ? 'Type your request... (e.g., "I need next Friday off")'
                : 'Type your response...'
              }
              disabled={isLoading}
              rows={1}
              className="w-full px-4 py-3 pr-12 bg-slate-50 border border-slate-200 rounded-xl
                         focus:outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-400
                         disabled:bg-slate-100 disabled:cursor-not-allowed
                         resize-none overflow-hidden text-sm text-slate-700 placeholder:text-slate-400
                         transition-all duration-200"
              style={{ minHeight: '48px', maxHeight: '150px' }}
            />
          </div>
          <button
            type="submit"
            disabled={isLoading || !input.trim()}
            className="flex-shrink-0 w-12 h-12 flex items-center justify-center
                       bg-gradient-to-r from-indigo-500 to-indigo-600
                       hover:from-indigo-600 hover:to-indigo-700
                       text-white rounded-xl shadow-lg shadow-indigo-500/30
                       disabled:from-slate-300 disabled:to-slate-300 disabled:shadow-none
                       disabled:cursor-not-allowed
                       transition-all duration-200 hover:scale-[1.02] active:scale-[0.98]"
          >
            <SendIcon className="w-5 h-5" />
          </button>
        </form>
        <p className="text-[10px] text-slate-400 text-center mt-2">
          Press Enter to send, Shift+Enter for new line
        </p>
      </div>
    </div>
  );
};

export default ChatInterface;
