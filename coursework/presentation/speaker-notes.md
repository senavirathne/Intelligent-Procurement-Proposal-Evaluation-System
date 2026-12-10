# Speaker notes and examiner questions

The timed talk lasts 10 minutes. Allow another 5 minutes for questions. The example recording uses synthetic narration and shows the application with fictional bids.

## 00:00–00:38 / The decision

**On screen**  Show the title slide. Invite the audience to consider the opening question.

Imagine a committee comparing three catering proposals. One supplier promises a fixed menu price. Several pages later, the same supplier reserves the right to adjust a charge. Which passage should determine the score?

This demonstration follows that question through the Intelligent Procurement Proposal Evaluation System. The historical invitation comes from the Central Bank of Sri Lanka. All three bidders and their supporting records are fictional. The voice in this recording is synthetic. The committee’s task is to decide which evidence deserves a closer reading.

## 00:38–01:28 / Tender and scoring scope

**On screen**  Distinguish the published invitation from the coursework weights.

The bank issued the invitation in February twenty twenty-four for catering at the Centre for Banking Studies in Rajagiriya. It covers a year of service and sets out obligations as concrete as the validity of a bid guarantee and the notice needed to supply a meal.

For the experiment, twelve selected obligations form a weighted rubric. Eligibility and documentation account for thirty-five points. Service delivery contributes twenty-nine, and commercial requirements account for thirty-six. These weights belong to the coursework design. The published selection clause names cost, quality and financial soundness. A committee applying the system to another procurement would need to approve a fresh rubric.

## 01:28–02:27 / Passage retrieval

**On screen**  Trace a requirement through both ranking signals and the evidence checks.

Each query pairs one requirement with one bidder. The search unit is a passage from that bid, identified by its page and paragraph. Keeping each bidder’s evidence pool separate prevents a certificate in one submission from supporting another.

The engine combines two views of a passage. The first uses B M twenty-five. A distinctive term helps more than a common word, and repeating it gives diminishing returns. The second compares vectors of catering concepts. Related expressions can point to the same capability even when two writers choose different words.

A passage can describe the right subject and still contradict the requirement. The subsequent checks inspect the retrieved text for individual conditions and exceptions. This distinction matters for the pricing example we will examine shortly.

## 02:27–03:13 / Weighted scoring

**On screen**  Work through the twelve-point pricing example.

Each requirement has a maximum contribution. Full support earns its weight. Partial support earns half that weight. An unaddressed requirement earns zero. Adding the contributions gives the overall score out of one hundred.

For the twelve-point pricing requirement, the three possible contributions are therefore twelve, six and zero. A bid that quotes in rupees can still leave its tax treatment, rate structure or price validity uncertain. A committee member should inspect those conditions before relying on the subtotal. The displayed figure measures support in the submitted text. The authenticity of a bank document or the quality of a delivered meal requires separate verification.

## 03:13–04:09 / Dashboard ranking

**On screen**  Open Overview and inspect the three scores. Locate the highest-ranked bid’s remaining gap.

Here is the working dashboard. Saffron Table scores ninety-six points. Palmyra Kitchens earns seventy. Ember and Grain scores twenty-eight and a half. Each total comes from twelve requirement-level decisions. You can reproduce it by multiplying each row’s weight by the credit its evidence earned.

Saffron’s high score still leaves a question about staff clearance. Bringing documents to the gate does not establish advance submission to the bank’s security office. The four-point shortfall comes from a single partially supported eight-point requirement.

Next, consider Palmyra Kitchens. Its commercial language gives the committee two apparently different answers about a price change. We can investigate without guessing from its overall score.

## 04:09–05:18 / Pricing evidence

**On screen**  Open Palmyra Kitchens and C1. Locate the fixed-price commitment and the later rider, then read the clarification.

In the evidence view, select Palmyra Kitchens and the pricing requirement, C one. Page five, paragraph five A, states that the tax-inclusive category prices will remain fixed. The signed rider on page six, paragraph six A, permits an eight percent surcharge when the supplier’s diesel cost rises by more than ten percent. Both statements occur in the same proposal.

A high-scoring search result can contain the expected currency and a menu rate. It cannot settle the question if another passage allows an adjustment. The committee should inspect both before deciding whether the offer is commercially acceptable.

A focused clarification would ask whether the supplier will withdraw the adjustment and confirm the quoted rates for the entire term. Recording the page references alongside that question lets a second reviewer check why it arose.

## 05:18–06:14 / Side-by-side comparison

**On screen**  Open Compare and examine pricing for two original submissions. Locate the same condition in the third bid if demonstrating live.

The comparison view holds the procurement requirement constant while the bidder changes. On pricing, Saffron gives the full commitment. Palmyra’s fuel clause qualifies its price. Ember’s limited validity also leaves the committee without fixed rates for the full term. Two partial grades can therefore have different explanations.

A lower score is a reason to review the relevant file. It cannot establish by itself that a kitchen lacks the capability in practice. In a real committee meeting I would show the relevant page before reading out a recommendation. Keeping the bidder, requirement and passage together helps the committee ask a question specific enough for the supplier to answer.

## 06:14–07:01 / Changing the input

**On screen**  Open Documents. Demonstrate adding a fictional proposal from a local file. During a live presentation, find the new bid on Overview and inspect a service row.

Consider adding a short test bid. It contains a limited service statement and deliberately leaves most of the tender unanswered. The dashboard can evaluate imported text under the same twelve rules that it used for the original submissions.

A passage promising buffet meals and individual packs belongs in a service comparison. It does not establish that the supplier has a valid bid guarantee or audited accounts. When trying your own test, read a supported row and an unaddressed row side by side, then identify the document you would need to close that gap.

Browser-side analysis allows the public application to operate without a paid model key or a server receiving the committee’s imported bid text.

## 07:01–08:12 / Evaluation against judgments

**On screen**  Return to the benchmark slide. Distinguish retrieval from compliance classification.

The project includes judgments for all thirty-six combinations of twelve requirements and three original bids. Each entry records an expected status and the passages a reader should inspect. Thirty pairs have at least one relevant passage. They support the retrieval measurements. The other six still matter when testing whether the system recognizes silence.

Precision at three asks what fraction of the first three results are relevant. Recall at three asks how much of the available relevant evidence appears in those positions. Mean average precision also rewards placing relevant passages early throughout the ranked list.

On these cases, both the lexical baseline and the hybrid ranker achieved ninety-five percent recall at three. All thirty-six predicted statuses agreed with the authored references. This experiment therefore provides no measured retrieval advantage for the hybrid configuration. It describes an authored development corpus. Independent assessors and previously unseen bids would give a stronger test of generalization.

## 08:12–09:09 / Security and reproducibility

**On screen**  Distinguish the browser-based public demo from proposed production controls.

The public site serves the application and fictional examples. The browser performs retrieval and scoring locally. A downloaded evidence report can still contain sensitive bid passages. In real procurement, access to the workstation and handling of exported files both matter.

The optional local language model can draft a clarification from the retrieved evidence. The deterministic score is computed separately. A reviewer should read the cited text before adopting the wording of any question.

For production, the buyer would need a controlled document store, access by committee role and a retention period. An independent evaluation should freeze the weights and evidence rules before testing a new set of bids. Record which conditions reviewers disagree about. Those disagreements may point to ambiguous requirements as well as weaknesses in the software.

## 09:09–10:00 / Committee decision

**On screen**  Return to the opening question and leave the public dashboard link visible.

Return to our opening question. A price commitment and a fuel exception occur in the same bid. An overall score helps us locate that issue quickly. The passages tell us what to ask the supplier. A committee can then seek a written clarification and record which terms it accepts under its own procurement procedure.

The system gives each weighted judgment a trail a reviewer can inspect, including the cases where the available text leaves a question open. The repository includes the application, sample documents, benchmark and reproduction instructions. The public demonstration opens from the final slide. We can now spend five minutes on questions or repeat one comparison using the dashboard.

## 10:00–15:00 / Examiner questions

Allow approximately one minute per answer. Choose questions raised by the audience.

1. **Who supplied the weights?** The 12 weights form a coursework rubric. CBSL names selection factors without publishing these numerical weights.
2. **Why can a relevant paragraph yield a partial grade?** A bid guarantee with an early expiry is relevant to the requirement. Its terms still leave a gap when compared with the required validity.
3. **Did hybrid search outperform BM25?** The measured metrics tied on the supplied development corpus. An independent set of paraphrases and new bids should test any improvement claim.
4. **Does an unaddressed row prove the bidder lacks the capability?** It identifies a gap in the evaluated evidence. Ask for the document or inspect the official submission.
5. **How should this system be validated for operational use?** Freeze the rubric, obtain appropriately governed held-out bids, and have two procurement assessors label them independently. Adjudicate disagreements and report errors by clause and class.
6. **How would you assess an unusually low price?** A separate commercial review should address affordability, comparability and price realism. The demonstrated score measures evidence coverage.

## Sources

- [Central Bank of Sri Lanka (2024), invitation and annexes](https://www.cbsl.gov.lk/sites/default/files/cbslweb_documents/about/tender_sec_20240225_providing_of_catering_services_to_centre_for_banking_studies_central_bank_of_sri_lanka_e.pdf)
- [Robertson and Zaragoza (2009), The Probabilistic Relevance Framework](https://www.nowpublishers.com/article/Details/INR-019)
- [Reproducible benchmark and source code](https://github.com/senavirathne/Intelligent-Procurement-Proposal-Evaluation-System)
