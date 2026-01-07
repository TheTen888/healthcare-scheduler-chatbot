/**
 * Gemini Service - Calls backend API for AI-powered request parsing
 *
 * This service sends requests to the backend /api/chat/parse endpoint,
 * which handles Gemini API calls server-side with proper authentication.
 */

import {
  ProviderConstraints,
  ConversationState,
  ParsedResponse,
} from "../types";
import { getAuthHeader } from "./authService";

// Use relative URL in production (same origin), absolute URL in development
const isProduction = import.meta.env.PROD;
const API_BASE_URL = isProduction ? '/api' : 'http://localhost:5001/api';

/**
 * Parse a provider's natural language request using the backend Gemini API.
 *
 * @param request - The user's message text
 * @param state - Current conversation state
 * @param currentConstraints - Current provider constraints
 * @returns Parsed response with structured data
 */
export const parseProviderRequest = async (
  request: string,
  state: ConversationState,
  currentConstraints: ProviderConstraints
): Promise<ParsedResponse> => {
  try {
    const response = await fetch(`${API_BASE_URL}/chat/parse`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...getAuthHeader(),
      },
      body: JSON.stringify({
        message: request,
        state: state,
        currentConstraints: currentConstraints,
      }),
    });

    const data = await response.json();

    if (!response.ok) {
      // Handle HTTP errors
      console.error('API error:', data.error);
      return {
        updatedConstraints: currentConstraints,
        systemResponse: data.systemResponse || "Sorry, I encountered an error. Please try again.",
      };
    }

    if (!data.success) {
      // Handle business logic errors (still 200 status)
      console.error('Parse error:', data.error);
      return {
        updatedConstraints: currentConstraints,
        systemResponse: data.systemResponse || "I'm having trouble understanding that. Could you please rephrase?",
      };
    }

    // Success - return the parsed data
    return {
      updatedConstraints: currentConstraints,
      systemResponse: data.systemResponse || '',
      parsedData: data.parsedData,
    };

  } catch (error) {
    console.error("Error parsing provider request:", error);

    let userFriendlyError =
      "Sorry, I encountered an error while processing your request. Please try again.";
    if (state !== "SCHEDULING") {
      userFriendlyError =
        "I'm having trouble understanding that. Could you please rephrase?";
    }

    return {
      updatedConstraints: currentConstraints,
      systemResponse: userFriendlyError,
    };
  }
};
