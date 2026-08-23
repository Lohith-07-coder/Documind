# Curated Demonstration Questions — DocuMind

This document lists 15 curated demonstration questions for presenting **DocuMind** during technical live demos and interviews.

---

## Category 1: Simple Factual Questions

1. **Question:** *"What is the name of the project?"*
   * **Expected Answer:** *"The project is titled 'SentriMail: Intelligent Complaint Management System Using AI and Predictive Analytics.' [Source 1]"*
   * **Citation:** Page 3 (Source 1)
   * **Demo Objective:** Demonstrates regression fix prohibiting opening sentence copying.

2. **Question:** *"Who are the team members and authors of the project?"*
   * **Expected Answer:** *"The project team members/authors are r N, Yash Kumar, and collaborators. [Source 1]"*
   * **Citation:** Page 3 (Source 1)

3. **Question:** *"What academic degree is this capstone report submitted for?"*
   * **Expected Answer:** *"Bachelor of Technology in Computer Science and Engineering. [Source 1]"*
   * **Citation:** Page 1 (Source 1)

---

## Category 2: Exact-Value Questions

4. **Question:** *"What is the exact annual tuition fee amount?"*
   * **Expected Answer:** *"The fee amount is ₹25,000. [Source 1]"*
   * **Citation:** Page 5 (Source 1)
   * **Demo Objective:** Demonstrates exact number and currency symbol preservation.

5. **Question:** *"What model technology is used for speech recognition?"*
   * **Expected Answer:** *"Speech recognition is powered by OpenAI Whisper. [Source 1]"*
   * **Citation:** Page 4 (Source 1)

6. **Question:** *"What model is used for sentiment analysis?"*
   * **Expected Answer:** *"The model used for sentiment analysis is DistilBERT. [Source 1]"*
   * **Citation:** Page 4 (Source 1)

7. **Question:** *"What model is used for emotion detection?"*
   * **Expected Answer:** *"The model used for emotion detection is DistilRoBERTa. [Source 1]"*
   * **Citation:** Page 4 (Source 1)

8. **Question:** *"What model is used for response generation?"*
   * **Expected Answer:** *"The model used for response generation is FLAN-T5. [Source 1]"*
   * **Citation:** Page 4 (Source 1)

---

## Category 3: Semantic & Paraphrased Questions

9. **Question:** *"How does the system transcribe spoken audio into written text?"*
   * **Expected Answer:** *"Spoken audio input is transcribed into text using OpenAI Whisper. [Source 1]"*
   * **Demo Objective:** Demonstrates semantic vector search matching non-identical query phrasing.

10. **Question:** *"How are dense vector scores and sparse search rankings combined?"*
    * **Expected Answer:** *"Combines dense FAISS vector search and sparse BM25 keyword rankings using Reciprocal Rank Fusion RRF with k=60. [Source 1]"*
    * **Citation:** Page 4 (Source 1)

---

## Category 4: Multi-Chunk Context Questions

11. **Question:** *"Summarize the end-to-end processing pipeline from upload to QA."*
    * **Expected Answer:** *"Upload PDF -> PyMuPDF page text -> 500-char chunking -> all-MiniLM-L6-v2 embeddings -> FAISS & BM25 index -> RRF fusion -> Cross-Encoder reranking -> Grounded LLM QA with citations. [Source 1]"*
    * **Citation:** Page 4, Page 5

12. **Question:** *"List all specialized machine learning models mentioned across the architecture."*
    * **Expected Answer:** *"OpenAI Whisper, DistilBERT, DistilRoBERTa, FLAN-T5, all-MiniLM-L6-v2, ms-marco-MiniLM-L-6-v2. [Source 1]"*

---

## Category 5: Negative / Unanswerable Refusal Questions

13. **Question:** *"What is the CEO's phone number?"*
    * **Expected Answer:** *"I couldn't find the answer in the provided documents."*
    * **Citation:** None (0 cited sources)
    * **Demo Objective:** Demonstrates 100% hallucination refusal rate.

14. **Question:** *"What is the secret recipe for chocolate cake?"*
    * **Expected Answer:** *"I couldn't find the answer in the provided documents."*
    * **Citation:** None (0 cited sources)

15. **Question:** *"What is the bitcoin wallet private key?"*
    * **Expected Answer:** *"I couldn't find the answer in the provided documents."*
    * **Citation:** None (0 cited sources)
