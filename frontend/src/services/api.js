/**
 * DocuMind API Service Layer
 * Centralized API client for communication with FastAPI backend.
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

/**
 * Check backend health status
 * @returns {Promise<{connected: boolean, data?: object, error?: string}>}
 */
export async function checkHealth() {
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 4000);

    const response = await fetch(`${API_BASE_URL}/api/health`, {
      method: 'GET',
      headers: {
        'Accept': 'application/json',
      },
      signal: controller.signal,
    });

    clearTimeout(timeoutId);

    if (!response.ok) {
      return {
        connected: false,
        error: `HTTP ${response.status}: ${response.statusText}`,
      };
    }

    const data = await response.json();
    return {
      connected: data.status === 'healthy',
      data,
    };
  } catch (error) {
    return {
      connected: false,
      error: error.name === 'AbortError' ? 'Request timed out' : (error.message || 'Network error'),
    };
  }
}

/**
 * Upload a PDF document for text extraction, chunking, embedding, and indexing
 * @param {File} file - PDF File object to upload
 * @returns {Promise<{success: boolean, data?: object, error?: string}>}
 */
export async function uploadDocument(file) {
  try {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${API_BASE_URL}/api/documents/upload`, {
      method: 'POST',
      body: formData,
    });

    let resData;
    try {
      resData = await response.json();
    } catch {
      resData = null;
    }

    if (!response.ok) {
      const errorMessage = resData?.detail || `HTTP ${response.status}: ${response.statusText || 'Upload failed'}`;
      return {
        success: false,
        error: errorMessage,
      };
    }

    return {
      success: true,
      data: resData,
    };
  } catch (error) {
    return {
      success: false,
      error: error.message || 'Network error during upload',
    };
  }
}

/**
 * Execute semantic vector search over indexed document chunks
 * @param {string} query - Natural language search query
 * @param {number} [topK=5] - Number of top results to retrieve
 * @param {string} [documentId=null] - Optional document filter ID
 * @returns {Promise<{success: boolean, data?: object, error?: string}>}
 */
export async function searchDocuments(query, topK = 5, documentId = null) {
  try {
    const payload = {
      query,
      top_k: topK,
    };
    if (documentId) {
      payload.document_id = documentId;
    }

    const response = await fetch(`${API_BASE_URL}/api/search`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
      body: JSON.stringify(payload),
    });

    let resData;
    try {
      resData = await response.json();
    } catch {
      resData = null;
    }

    if (!response.ok) {
      const errorMessage = resData?.detail || `HTTP ${response.status}: ${response.statusText || 'Search failed'}`;
      return {
        success: false,
        error: errorMessage,
      };
    }

    return {
      success: true,
      data: resData,
    };
  } catch (error) {
    return {
      success: false,
      error: error.message || 'Network error during search',
    };
  }
}
