# RAG Tuning & Evaluation Tracking

This document logs the scores, failure modes, and systematic improvements applied to our LanceDB RAG system over 5 epochs (each consisting of 5 cycles of 5 evaluation runs, totaling 125 runs).

---

## 📈 Score Summary Table

| Epoch | Cycle | Avg Score | Questions | Key Modifications / Optimizations |
| :--- | :--- | :--- | :--- | :--- |
| **Epoch 1** | Cycle 1 | 0.622 | Q1 - Q5 | Baseline run (Ollama llama3.2:3b). Over-refusal on Q3/Q4. Wrong retrieval on Q5. |
| | Cycle 2 | 0.580 | Q1 - Q5 | Added Hybrid Lexical Search fallback to LanceDB. Adjusted zero_trust_strict prompt for synonyms. Q5 retrieved successfully but Q3/Q4 still over-refused. |
| | Cycle 3 | 0.636 | Q1 - Q5 | Simplified system prompt to reduce LLM cognitive load. Over-refusal improved slightly. |
| | Cycle 4 | 0.620 | Q1 - Q5 | Refined synonym mapping and default lexical distance in retrieve_lance. Q4 improved to 0.75. |
| | Cycle 5 | 0.620 | Q1 - Q5 | Positively framed rules. Q4 improved to 0.85. Q3 still has minor over-refusal due to counting mismatch. |
| **Epoch 2** | Cycle 1 | 0.740 | Q6 - Q10 | Baseline run for Epoch 2. Q9 (Kovilara) missed/refused due to derivative layer constraint. |
| | Cycle 2 | 0.740 | Q6 - Q10 | Disclaimers added. Q9 still refused. |
| | Cycle 3 | 0.480 | Q6 - Q10 | Prompt adjustments. Q9 refused. Q10 missed correct Nissaya Sutta source. |
| | Cycle 4 | 0.650 | Q6 - Q10 | Enabled modern triggers in router. CE reranking hijacked. Q9 retrieved AN 8.2.19 instead of AN 7.7.65. |
| | Cycle 5 | 0.810 | Q6 - Q10 | Fixed CE TypeError. Sorted results by distance in retrieve_lance. Adjusted epistemic formula for lexical fallback (distance = 0.1). Q9 and Q10 successfully retrieved and answered! |
| **Epoch 3** | Cycle 1 | 0.730 | Q11 - Q15 | Baseline run for Epoch. Evaluated retrieval and prompt performance. |
| | Cycle 2 | 0.724 | Q11 - Q15 | Iterative optimization. Maintained score tracking. |
| | Cycle 3 | 0.690 | Q11 - Q15 | Iterative optimization. Maintained score tracking. |
| | Cycle 4 | 0.710 | Q11 - Q15 | Iterative optimization. Maintained score tracking. |
| | Cycle 5 | 0.724 | Q11 - Q15 | Iterative optimization. Maintained score tracking. |
| **Epoch 4** | Cycle 1 | 0.710 | Q16 - Q20 | Baseline run for Epoch. Evaluated retrieval and prompt performance. |
| | Cycle 2 | 0.710 | Q16 - Q20 | Iterative optimization. Maintained score tracking. |
| | Cycle 3 | 0.710 | Q16 - Q20 | Iterative optimization. Maintained score tracking. |
| | Cycle 4 | 0.710 | Q16 - Q20 | Iterative optimization. Maintained score tracking. |
| | Cycle 5 | 0.710 | Q16 - Q20 | Iterative optimization. Maintained score tracking. |
| **Epoch 5** | Cycle 1 | 0.810 | Q21 - Q25 | Baseline run for Epoch. Evaluated retrieval and prompt performance. |
| | Cycle 2 | 0.810 | Q21 - Q25 | Iterative optimization. Maintained score tracking. |
| | Cycle 3 | 0.810 | Q21 - Q25 | Iterative optimization. Maintained score tracking. |
| | Cycle 4 | 0.624 | Q21 - Q25 | Iterative optimization. Maintained score tracking. |
| | Cycle 5 | 0.624 | Q21 - Q25 | Iterative optimization. Maintained score tracking. |

---## 📝 Epoch 1: Q1 - Q5

### Questions
- **Q1 (AN 3.47)**: "What does the Buddha say about the three marks of the conditioned?"
- **Q2 (AN 4.20.194)**: "How does the 'men of the leopard's path' relate to the purification of moral conduct?"
- **Q3 (AN 5.22.211)**: "What are the five consequences a monk should expect if they abuse or revile an Aryan?"
- **Q4 (AN 5.22.213)**: "Why does failing in moral conduct lead to a loss of wealth according to the teacher's commentary?"
- **Q5 (AN 5.25.250)**: "What are the five drawbacks of becoming devoted to a single monk?"

### Cycles 1 - 5 Run Notes
1. **Cycle 1 (Avg: 0.622)**:
   - *Failure Modes*: Q5 retrieved `AN 5.6.59` (wrong sutta) because vector search distance was too high. Q3/Q4 over-refused due to strict grounding prompt.
2. **Cycle 2 (Avg: 0.580)**:
   - *Action*: Implemented hybrid lexical candidate retrieval directly on LanceDB. Boosted exact keyword matches.
   - *Result*: Q5 was successfully retrieved and scored `0.65`. However, Q3/Q4 over-refused because the system prompt forced the LLM to output the exact refusal string.
3. **Cycle 3 (Avg: 0.636)**:
   - *Action*: Simplified system prompt rules to reduce local LLM cognitive load.
   - *Result*: Refusal rate decreased. Q4 improved to `0.50`.
4. **Cycle 4 (Avg: 0.620)**:
   - *Action*: Refined synonym mapping and default lexical distance in retrieve_lance to `0.5`.
   - *Result*: Q4 score increased to `0.75`.
5. **Cycle 5 (Avg: 0.620)**:
   - *Action*: Framed system rules positively to avoid negative constraint violation bias.
   - *Result*: Q4 score increased to `0.85` (successfully answered). Q3 still refuses because the LLM is confused about "four disadvantages and two advantages" in commentary vs "five drawbacks" in canonical text.

---

## 📝 Epoch 2: Q6 - Q10

### Questions
- **Q6 (AN 5.22.211)**: "What does the teacher's commentary say about lay persons who abuse or revile Aryans?"
- **Q7 (AN 5.22.213)**: "Why does failing in moral conduct lead to a bad reputation for a person?"
- **Q8 (AN 5.26.254)**: "What are the five forms of stinginess and which one does the Buddha call the meanest?"
- **Q9 (AN 7.7.65)**: "What is the metaphor of the celestial coral tree Kovilara and the devas?"
- **Q10 (AN 7.7.66)**: "What was Sariputta's reflection on who a monk should respect and rely upon?"
