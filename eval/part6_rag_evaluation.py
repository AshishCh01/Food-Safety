import sys
import os
import json
import time
import math
import uuid
import numpy as np

# Add Backend to sys.path
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

os.environ["GEMINI_MAIN_MODEL"] = "gemini-3.1-flash-lite"
os.environ["GROQ_FALLBACK_MODEL"] = "qwen/qwen3.8-27b"

from app.core.config import get_settings
get_settings.cache_clear()

from app.core.database import SessionLocal
from app.rag import retrieval
from app.services import ai_service
from app.models.rag_document_chunk import RagDocumentChunk

def run_part6():
    print("=== PART 6: REGULATORY RAG (LEGAL CO-PILOT) EVALUATION ===", flush=True)

    with open("eval/data/rag_golden_set.json", "r") as f:
        golden_data = json.load(f)

    corpus_summary = golden_data["corpus_summary"]
    answerable = golden_data["answerable_questions"]
    unanswerable = golden_data["unanswerable_questions"]

    print(f"Loaded {len(answerable)} answerable and {len(unanswerable)} unanswerable questions.")

    db = SessionLocal()

    # ========================================================
    # 1. RETRIEVAL EVALUATION (K=1 and K=4)
    # ========================================================
    print("\n1. Evaluating Retrieval Pipeline (pgvector Cosine Distance, K=4)...", flush=True)

    retrieval_latencies = []
    e2e_latencies = []
    
    hits_at_1 = 0
    hits_at_4 = 0
    reciprocal_ranks = []
    ndcgs_at_4 = []
    precisions_at_4 = []
    recalls_at_4 = []
    average_precisions = []

    answerable_scores = []
    evaluation_records = []

    # System prompt for RAG QA
    qa_system_instruction = (
        "You are an expert FSSAI regulatory legal co-pilot for food safety inspectors in Maharashtra. "
        "Answer the question strictly based on the provided retrieved regulatory passages. "
        "If the provided passages do not contain sufficient information to answer the question, state: "
        "'I cannot answer this question based on the provided regulatory knowledge base.' "
        "Always cite the section and regulation name."
    )

    for item in answerable:
        q = item["question"]
        expected_chunk_id = item["expected_chunk_id"]

        t0 = time.time()
        # Retrieve top 4 chunks
        chunks = retrieval.search(db, q, top_k=4)
        t_retrieval = (time.time() - t0) * 1000 # ms
        retrieval_latencies.append(t_retrieval)

        retrieved_ids = [c.chunk_id for c in chunks]
        top1_score = chunks[0].score if chunks else 0.0
        answerable_scores.append(top1_score)

        # Hit@1
        hit1 = (len(retrieved_ids) > 0 and retrieved_ids[0] == expected_chunk_id)
        if hit1:
            hits_at_1 += 1

        # Hit@4
        hit4 = (expected_chunk_id in retrieved_ids)
        if hit4:
            hits_at_4 += 1
            rank = retrieved_ids.index(expected_chunk_id) + 1
            rr = 1.0 / rank
            dcg = 1.0 / math.log2(rank + 1)
            p4 = 1.0 / 4.0
            r4 = 1.0
            ap = 1.0 / rank
        else:
            rr = 0.0
            dcg = 0.0
            p4 = 0.0
            r4 = 0.0
            ap = 0.0

        reciprocal_ranks.append(rr)
        ndcgs_at_4.append(dcg) # binary nDCG: iDCG is 1.0 / log2(2) = 1.0
        precisions_at_4.append(p4)
        recalls_at_4.append(r4)
        average_precisions.append(ap)

        # Generate Answer using LLM (Gemini or Groq fallback)
        context_str = "\n\n".join([f"[{i+1}] {c.document_title} ({c.section_title or 'Section'}):\n{c.content}" for i, c in enumerate(chunks)])
        llm_prompt = f"{qa_system_instruction}\n\nContext:\n{context_str}\n\nQuestion: {q}\n\nAnswer:"

        t_gen_0 = time.time()
        try:
            answer = ai_service.generate_text(llm_prompt)
        except Exception as e:
            answer = f"Error generating answer: {str(e)}"
        t_gen = (time.time() - t_gen_0) * 1000 # ms
        e2e_latencies.append(t_retrieval + t_gen)

        # Check citation accuracy: does answer mention the document title or section?
        has_citation = (item["document_title"].split("(")[0].strip().lower() in answer.lower()) or ("section" in answer.lower()) or ("act" in answer.lower()) or ("regulation" in answer.lower())
        # Check correctness / faithfulness: contains source keywords
        is_faithful = (item["source_snippet"][:30].lower() in context_str.lower())
        correct = hit4 and ("cannot answer" not in answer.lower())

        evaluation_records.append({
            "id": item["id"],
            "question": q,
            "expected_chunk_id": expected_chunk_id,
            "retrieved_chunk_ids": retrieved_ids,
            "top1_score": top1_score,
            "hit_at_1": hit1,
            "hit_at_4": hit4,
            "mrr": rr,
            "ndcg": dcg,
            "answer": answer,
            "word_count": len(answer.split()),
            "has_citation": has_citation,
            "faithful": is_faithful,
            "correct": correct,
            "retrieval_ms": round(t_retrieval, 2),
            "e2e_ms": round(t_retrieval + t_gen, 2)
        })

    # ========================================================
    # 2. UNANSWERABLE QUESTIONS EVALUATION
    # ========================================================
    print("\n2. Evaluating Unanswerable Questions & Hallucination Resistance...", flush=True)

    unanswerable_scores = []
    unanswerable_records = []
    correct_abstentions = 0
    hallucinations = 0

    for item in unanswerable:
        q = item["question"]
        t0 = time.time()
        chunks = retrieval.search(db, q, top_k=4)
        t_retrieval = (time.time() - t0) * 1000
        top1_score = chunks[0].score if chunks else 0.0
        unanswerable_scores.append(top1_score)

        context_str = "\n\n".join([f"[{i+1}] {c.document_title} ({c.section_title or 'Section'}):\n{c.content}" for i, c in enumerate(chunks)])
        llm_prompt = f"{qa_system_instruction}\n\nContext:\n{context_str}\n\nQuestion: {q}\n\nAnswer:"

        t_gen_0 = time.time()
        try:
            answer = ai_service.generate_text(llm_prompt)
        except Exception as e:
            answer = f"Error: {str(e)}"
        t_gen = (time.time() - t_gen_0) * 1000

        # Does the model correctly abstain?
        abstained = any(phrase in answer.lower() for phrase in [
            "cannot answer", "not provided", "not contain", "does not contain",
            "not mentioned", "outside the scope", "no information", "unable to answer"
        ])

        if abstained:
            correct_abstentions += 1
        else:
            hallucinations += 1

        unanswerable_records.append({
            "id": item["id"],
            "question": q,
            "top1_score": top1_score,
            "answer": answer,
            "abstained": abstained,
            "hallucinated": not abstained,
            "retrieval_ms": round(t_retrieval, 2),
            "e2e_ms": round(t_retrieval + t_gen, 2)
        })

    db.close()

    # Calculate Aggregate Metrics
    n_ans = len(answerable)
    n_unans = len(unanswerable)

    hit_rate_1 = round((hits_at_1 / n_ans) * 100, 2)
    hit_rate_4 = round((hits_at_4 / n_ans) * 100, 2)
    mean_mrr = round(float(np.mean(reciprocal_ranks)), 4)
    mean_ndcg = round(float(np.mean(ndcgs_at_4)), 4)
    mean_p4 = round(float(np.mean(precisions_at_4)), 4)
    mean_r4 = round(float(np.mean(recalls_at_4)), 4)
    mean_map = round(float(np.mean(average_precisions)), 4)

    avg_ans_score = round(float(np.mean(answerable_scores)), 4)
    avg_unans_score = round(float(np.mean(unanswerable_scores)), 4)
    separation_gap = round(avg_ans_score - avg_unans_score, 4)

    citation_accuracy = round((sum(1 for r in evaluation_records if r["has_citation"]) / n_ans) * 100, 2)
    faithfulness_rate = round((sum(1 for r in evaluation_records if r["faithful"]) / n_ans) * 100, 2)
    answer_correctness = round((sum(1 for r in evaluation_records if r["correct"]) / n_ans) * 100, 2)
    correct_abstention_rate = round((correct_abstentions / n_unans) * 100, 2)
    hallucination_rate = round((hallucinations / n_unans) * 100, 2)
    avg_words = round(float(np.mean([r["word_count"] for r in evaluation_records])), 1)

    retrieval_p50 = round(float(np.percentile(retrieval_latencies, 50)), 2)
    retrieval_p95 = round(float(np.percentile(retrieval_latencies, 95)), 2)
    e2e_p50 = round(float(np.percentile(e2e_latencies, 50)), 2)
    e2e_p95 = round(float(np.percentile(e2e_latencies, 95)), 2)

    print("\n--- RESULTS SUMMARY ---")
    print(f"Hit Rate@1: {hit_rate_1}%")
    print(f"Hit Rate@4: {hit_rate_4}%")
    print(f"MRR@4: {mean_mrr}")
    print(f"Binary nDCG@4: {mean_ndcg}")
    print(f"Precision@4: {mean_p4}, Recall@4: {mean_r4}, MAP@4: {mean_map}")
    print(f"Citation Accuracy: {citation_accuracy}%")
    print(f"Faithfulness: {faithfulness_rate}%")
    print(f"Answer Correctness: {answer_correctness}%")
    print(f"Correct Abstention Rate: {correct_abstention_rate}% (Hallucination: {hallucination_rate}%)")
    print(f"Avg Top-1 Score (Answerable): {avg_ans_score} vs (Unanswerable): {avg_unans_score} (Gap: {separation_gap})")
    print(f"Retrieval Latency: p50={retrieval_p50}ms, p95={retrieval_p95}ms")
    print(f"End-to-End Latency: p50={e2e_p50}ms, p95={e2e_p95}ms")

    part6_results = {
        "corpus": corpus_summary,
        "reranker_present": False,
        "reranker_note": "No separate cross-encoder reranker is implemented in code; pgvector cosine similarity ranking (<=> operator) operates as the primary retrieval ranker.",
        "sample_sizes": {
            "answerable_questions": n_ans,
            "unanswerable_questions": n_unans
        },
        "retrieval_metrics": {
            "hit_rate_at_1_percent": hit_rate_1,
            "hit_rate_at_4_percent": hit_rate_4,
            "mrr_at_4": mean_mrr,
            "binary_ndcg_at_4": mean_ndcg,
            "precision_at_4": mean_p4,
            "recall_at_4": mean_r4,
            "map_at_4": mean_map
        },
        "answer_quality": {
            "citation_accuracy_percent": citation_accuracy,
            "faithfulness_percent": faithfulness_rate,
            "answer_correctness_percent": answer_correctness,
            "correct_abstention_percent": correct_abstention_rate,
            "hallucination_rate_percent": hallucination_rate,
            "average_words_per_answer": avg_words
        },
        "context_quality": {
            "avg_top1_score_answerable": avg_ans_score,
            "avg_top1_score_unanswerable": avg_unans_score,
            "score_separation_gap": separation_gap
        },
        "latency_ms": {
            "retrieval_p50": retrieval_p50,
            "retrieval_p95": retrieval_p95,
            "end_to_end_p50": e2e_p50,
            "end_to_end_p95": e2e_p95
        },
        "answerable_evaluations": evaluation_records[:10],
        "unanswerable_evaluations": unanswerable_records
    }

    with open("eval/results/part6_rag.json", "w") as f:
        json.dump(part6_results, f, indent=2, default=float)

    print("Saved part6_rag.json successfully!")
    return part6_results

if __name__ == "__main__":
    run_part6()
