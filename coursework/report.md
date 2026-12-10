# Evaluating catering proposals against the CBSL tender

An evidence-led information retrieval study for the Centre for Banking Studies case

**MSc in Computer Science · Information Retrieval · Individual coursework support**

## 1. The decision the application supports

A committee member receiving three catering proposals needs to answer small questions with substantial consequences. Which bidder can supply meals on the notice available to the training centre? Whose quoted prices remain valid for the required period? Where does a supplier identify the document supporting its claim? The same word can lead to several different answers. A guarantee for performance after award, for example, has little bearing on whether an acceptable bid instrument was available at opening. This study treats each question as a search for evidence within one supplier's submission, followed by a separate decision about what the evidence establishes.

The case comes from the Central Bank of Sri Lanka's invitation of 25 February 2024, reference 09/04/017/2024/001. The planned service ran from April 2024 to March 2025 at its Centre for Banking Studies in Rajagiriya. The invitation is sufficiently detailed to distinguish eligibility, day-to-day operations and commercial evidence. It also illustrates an important limit on automation. Clause 10 identifies cost, quality and financial soundness as selection considerations and leaves selection to the Bank. The source describes more work than reading an offer, including inspection of eligible bidders' sites. A historical invitation provides a stable reference against which every interpretation in this exercise can be checked (Central Bank of Sri Lanka, 2024).

The objective is to compare what bids document under a published teaching rubric. Each score links back to a requirement and to the wording used to reach the assessment. A reviewer can inspect weaknesses, compare the same obligation across vendors and formulate a question that might resolve uncertainty. The resulting order prioritises committee reading. A contract decision would also require the authorised selection process, verification of original instruments and consideration of economic value. A bidder with well documented terms could still offer expensive meals. The screen therefore describes a compliance score, expressed in points out of one hundred.

The study asks whether alternative vendor wording can be retrieved, whether missing conditions change a grade, and whether a reviewer can explain a score difference. Passage judgements, compliance labels and a worked comparison test these questions separately. Those distinctions also support diagnosis. A missing paragraph may require a change to the search representation, whereas a mistaken decision on a correctly retrieved paragraph calls for a change to the assessment rule.

The deliverables include an adapted case brief, three fictional bids, an executable dashboard, a reproducible benchmark and materials for the demonstration. This is an AI-assisted technical report supplied for individual review. The vendor names, records and commercial figures are teaching material. They carry no finding about an actual bidder or the outcome of the historical procurement. The learner should verify the sources, repeat the experiment, record their own observations and apply the module's authorship and disclosure requirements before submission.

## 2. Research informing the design

### Lexical and semantic retrieval

A retrieval system estimates the usefulness of a document for an information need. Here the document is a passage and the information need is one numbered requirement. Terms that are rare across a collection can be more diagnostic than frequent words. In this case, “clearance” and “audited” may identify useful passages, while “supplier” occurs in many sections. BM25 combines this intuition with term-frequency saturation and document-length normalisation. Repeating a word eventually adds little weight. Length adjustment helps a concise assertion compete with a long list of equipment or menus (Robertson and Zaragoza, 2009).

Lexical scoring has practical advantages for quantities and named instruments. A query for an amount or a certificate can be followed directly into the text. Domain synonyms complicate the match. A caterer might describe insulated meal boxes where the invitation speaks of packs, or refer to crockery and cutlery as service ware. Another complication is direction. A sentence requesting the client to supply plates is highly relevant to a requirement about who supplies them. It is evidence against a positive finding. Relevance and fulfilment therefore need two different outputs even when they use the same passage.

Dense retrieval offers another approach. A dual encoder can learn representations of questions and passages and use their similarity to identify candidates. Training and evaluation on a particular distribution matter. Results for open-domain question answering provide evidence about that task and motivate experiments here, while a specialised tender may contain expressions and dates absent from the training examples (Karpukhin et al., 2020). A neural score also gives the committee little immediate explanation of why two passages were close. A useful comparison in future work would measure how often a local multilingual encoder recovers relevant paragraphs missed by the disclosed vocabulary.

This implementation uses recognisable capability concepts as its second representation. A set of terms points to a common subject such as inspection, meal format or financial statements. A vector records the concepts expressed by a passage and cosine similarity measures how closely its direction aligns with the requirement. The dimensions can be inspected individually. The distinction between preferred labels, alternative labels and relations between concepts is well established in knowledge organisation (Isaac and Summers, 2009). The project's small vocabulary borrows that distinction and stores it in an application-friendly representation. Extending it requires linguistic knowledge and examples of where a proposed synonym would be misleading.

### Evidence, language generation and scale

A language model may produce a fluent answer even when the decisive detail is missing from a prompt. Retrieval-augmented generation provides a way to condition a response on external passages. Lewis et al. (2020) studied a learned combination of retrieval and generation on knowledge-intensive tasks. For this procurement case the essential design choice is the material passed to the answering stage. The generator needs the requirement, available evidence and the specific condition that remains unresolved. Giving it the entire tender and all three bids together would make attribution difficult and unnecessarily expose one supplier's language when asking about another.

The public path selects a requirement-specific clarification request for a weak finding, shows missing conditions, and adds the bid and tender coordinates. This makes it possible to reproduce a question without a model subscription or a sampling decision. An optional local model provides a separate experiment in wording. A retrieval metric measures whether the right context was available. A judge of a generated question must additionally ask whether each factual premise follows from that context, whether the question requests the missing information and whether the vendor can answer it. An eloquent answer to a different question would fail this test.

Vector databases add storage, metadata filtering, indexing and access patterns around vector representations. Approximate nearest-neighbour search can reduce the cost of finding candidates in a large collection. Johnson, Douze and Jégou (2017) describe exact, approximate and compressed search at scales far beyond this case. Three proposals of six pages each can be searched exactly in memory. This permits a reader to follow the entire search surface and removes a separately hosted index from the demonstration. A production system with many procurements could evaluate a persistent index, provided every search enforces the permitted tender, vendor and document version.

The experimental design follows the principle that ranked retrieval should be evaluated against stated relevance judgements and a defined collection. Precision describes how much returned material is useful. Recall describes how much useful material was found. Rank-aware measures reward placing useful evidence early, which matters when a committee reads only a few passages per requirement (Manning, Raghavan and Schütze, 2008). A second source can be just as important as the first. A qualification in a commercial appendix can alter the interpretation of a promise in an executive summary. Finding that second passage has practical value even if the first passage already looks persuasive.

## 3. Turning a historical tender into a testable case

### Requirement boundaries and weights

The case brief selects twelve review units and preserves their connection to the official invitation. The weights are academic assumptions. The four eligibility checks receive 35 points, the four service checks receive 29 and the four commercial checks receive 36. The distribution gives eight points to the bid instrument because a missing or unsuitable security warrants prompt attention, and twelve to the rate conditions because a price qualifier can affect every service category. These choices support transparent sensitivity analysis. A real committee would need its approved evaluation design before accepting or opening quotations.

| ID | What the reviewer should find | Points |
| --- | --- | --- |
| E1 | Domestic business registration and the supporting record | 6 |
| E2 | Two institutional clients, the qualifying three-year period and reference evidence | 9 |
| E3 | An owned hygienic kitchen and evidence of the facilities | 10 |
| E4 | A local public-health inspection certificate valid at bid close | 10 |
| S1 | Capacity for buffet and requested packed meals and refreshments | 9 |
| S2 | The supplier's own serving equipment and tableware | 5 |
| S3 | Ability to supply on one day's notice | 7 |
| S4 | Advance provision of staff police clearances to CBSL security | 8 |
| C1 | Flat category rates in tax-inclusive rupees, firm through the contract period | 12 |
| C2 | A qualifying LKR 50,000 bid instrument and its required validity | 8 |
| C3 | Three years of audited statements ending at an accepted reporting date | 9 |
| C4 | Separate programme invoices within one week of service | 7 |

Some superficially simple requirements contain independent observations. A supplier could produce a genuine local registration while providing only one client reference. A kitchen photograph may establish the existence of equipment while leaving ownership unclear. The evidence for C2 involves the type of instrument, the amount, the beneficiary, the relevant bank and the expiry. Identifying this structure makes a partial result interpretable. Where a count, date or qualification matters, the reviewer needs the underlying wording in addition to a label. For C3, two years of audited accounts plus an unaudited forecast fall short of the three years required in the case.

The source also establishes the direction of obligations. Under the payment provision the caterer invoices by programme within a week. The Bank's payment period follows receipt and review. Treating both time limits as supplier obligations would create an artificial discrepancy. Similarly, one day's notice in Annex II concerns the notice available to the director for a particular day's requirement. It should prompt a search for the vendor's ability to respond when given that notice. These examples informed the decision to pair each query with a source locator and a statement of the evidence sought (Central Bank of Sri Lanka, 2024, pp. 2, 7).

Several source tasks remain with a human panel. These include inspecting the kitchen, judging actual food, reviewing full menu schedules, checking signed originals and confirming submission formalities. Annex IV concerns bid security, whereas the post-award performance instrument appears separately. The system has no basis for inferring a valid bid guarantee from the presence of a larger post-award amount. Keeping a separate source map makes the extent of automation inspectable. A committee could extend the profile after agreeing how a new clause should be judged and adding difficult examples to the evaluation set.

### Documents and judgement units

The three submissions simulate suppliers responding in different voices. Each has a stable identifier and page-addressed passages. A useful paragraph contains a commitment, dates or an operational example in its surrounding context. Other paragraphs concern the practical running of a catering service without necessarily answering a scored requirement. This gives retrieval a meaningful choice. Simply repeating the requirement identifier at the start of an answer would make lookup trivial and conceal whether the search process understood alternative wording.

The smallest addressable item in the fixture is a passage within one bid. A page number gives the reviewer a way to find the original wording in the companion PDF. The bid identity completes the address because all three documents can have a first page and first paragraph. Keeping this identity in evidence records also allows a reviewer to trace a cross-section contradiction. A price commitment on one page and a later exception on another can be displayed together with their distinct positions.

The judgement file records an expected grade, relevant passage identifiers and a rationale for every bid–requirement pair. A passage that reveals a shortfall can be highly relevant. Silence is a separate case. Assigning a random catering paragraph as the answer to an unaddressed requirement would inflate apparent coverage and produce misleading questions. The fixture judgements are an authored development reference. Their shared origin with the case material limits the claim that can be made for the benchmark. An independent assessment would require readers who had not designed the examples or adjusted the vocabulary.

## 4. From bid text to a traceable score

### Retrieval and evidence assessment

The browser receives the public case data and interprets the requirements against each bid in turn. Passage text supplies searchable content. Coordinates travel with the text through ranking and display. BM25 uses k1 = 1.2 and b = 0.75, with document frequency calculated separately for each bidder. The engine normalises each lexical score against the maximum for that query and bid. A passage vector counts alias matches in each of twelve capability dimensions. The target is a unit vector in the requirement's dimension. The hybrid score gives 55% to the normalised BM25 score and 45% to cosine similarity. This score orders passages for one query. Each lexical denominator comes from a different bid, so the magnitude cannot be interpreted as a cross-vendor probability.

Assessment inspects candidates in the first five positions that contain a concept anchor for the requirement. It also scans every anchored paragraph for conflicting terms or adverse dates, retaining a qualification found further down the ranking. Rules recognise positive facets and accumulate them across passages. Explicit qualifications prevent a full grade. Dates must match a recognised validity expression before comparison. The system saves the original text for display while normalising searchable forms such as comma-separated sums and written numbers. Equal overall scores share a rank. These details make the result reproducible, while the restricted scope of the language patterns makes paraphrases a valuable test.

![System architecture](figures/architecture.png)

A good retrieval score by itself is insufficient for an assessment. A passage describing a licence application may contain the inspector's title and the kitchen address. An evaluator still needs an indicator for validity at the relevant time. A full grade requires the conditions represented in the profile to be satisfied. A partial grade records usable but insufficient or qualified evidence. An unaddressed grade records that the engine found no qualifying evidence of a response. Each outcome is an interpretation of the submitted text. Validating a signature, confirming an issuer or assessing an actual kitchen would require separate evidence and authority.

Numerical aggregation is deliberately simple. Let the grade for a requirement be one for full coverage, one half for partial coverage and zero for an unaddressed requirement. Multiplying that value by the assigned requirement weight gives the contribution to the overall score. The sum is already on a hundred-point scale. For the twelve-point pricing requirement, movement from full to partial changes the total by six points. For the five-point equipment requirement the same change costs two and a half points. Reviewers can therefore connect the size of a difference to the committee's published teaching assumptions.

The half-credit convention compresses a range of situations. A missing expiry date and an explicit refusal to hold a quoted price can both generate a partial grade while calling for different responses. The risk and clarification view provides that context. A weighted total is also compensatory. Strong evidence on several lower-weight requirements can offset an important weakness. Before using such a number in an actual decision, the committee would need an agreed treatment for mandatory gates, a procedure for ambiguous evidence and a policy for correcting mistakes before awards are determined.

### Grounding clarifications

A clarification should help a vendor supply the smallest piece of information needed for a fair judgement. If the retrieved text supports the amount of an instrument but omits its validity, the relevant follow-up concerns the missing bank record or date. A broad request to resubmit the entire offer creates work and offers little diagnostic value. If two passages qualify one another, the reviewer needs both coordinates to ask which term governs the offer. When the search finds no substantive evidence, the requirement is the basis for the question. Attributing an omission to a retrieved but unrelated paragraph would misrepresent the supplier.

The optional model path is designed for local operation. It can turn selected facts and missing conditions into a proposed question, leaving the deterministic assessment and numerical result intact. Local model availability, resource requirements and output quality vary. An evaluator needs a model identifier, a preserved input and the returned output before making a reproducibility claim about generated wording. A model's response should be read against the cited passages, even where its grammar and tone are persuasive. The browser path supplies a usable reference for comparison without incurring a per-request charge.

## 5. Dashboard development and committee use

The first design decision was to preserve evidence coordinates before building the results screen. A summary graph is easy to draw from three numbers, but a score becomes difficult to defend if the originating paragraph has been lost. The case files supply the vocabulary, weight, document and paragraph identity needed for the initial demonstration. Working from those files before introducing document import made the in-memory assessment repeatable. It also gave the evaluation harness the same input units as the dashboard.

The next development step linked requirement-level findings to the ranked overview. A committee member can begin with all bids on a common scale and then inspect one requirement across suppliers. A matrix or detailed row carries more useful information than a second list of percentages. The reviewer can see whether a difference arises from a common weakness, a unique strength or a requirement with a large weight. The overview below uses the default fictional case. Its numbers refer to the version of the prototype and fixtures described in the evaluation.

![Dashboard overview for the three demonstration bids](figures/overview.png)

The committee member can open a weak requirement and read its quoted text, location and uncovered conditions. A page reference is valuable when a decision turns on the grammatical subject of a sentence. A vendor who asks the buyer to supply plates may mention all the expected items while reversing responsibility. Displaying the passage alongside the governing requirement helps a reader recognise the error.

![Requirement-level evidence and source coordinates](figures/evidence.png)

A side-by-side comparison supports a different question. Two vendors can have similar totals and different exposure to service disruption. One may describe strong operating capacity while leaving a financial condition open. Another may provide complete financial documents yet depend on a longer confirmation period. An evaluator can hold the requirement constant and compare each response on the same terms. The review should identify the uncertainty, record the passage that creates it, and ask the minimum clarification needed to proceed. The commercial decision remains with the authorised committee.

![Side-by-side comparison in the running application](figures/comparison.png)

The import path extends the demonstration beyond the sample scores. Structured input preserves defined passage boundaries. For plain text or an extracted PDF, the system must derive units from the file. Paragraph breaks, repeated headers and column order can affect what the algorithm sees. A reader who supplies a scan without a usable text layer may need an independently checked transcription. Recovering characters through optical recognition would introduce another source of error, particularly for a date or an amount. A newly imported bid can expose a failure for adjudication, while the published benchmark applies to its documented fixture.

## 6. Experimental protocol

### Defining a query and a relevant result

The experimental unit is one requirement applied to one identified bid. Each system therefore answers thirty-six assessment queries under the same twelve requirements. For retrieval, a result counts as relevant when its identifier appears in the corresponding judgement record. This includes an adverse condition, an exception or only one part of a multi-part answer. The ranker cannot gain credit for finding an excellent match in a competing document. A status label has a different target. It must match the expected three-way judgement for the entire requirement within the named submission.

A lexical-only baseline tests the contribution of domain mapping to passage ordering. It runs on the same bids and query definitions used by the hybrid method. Holding the content and relevance records constant makes the comparison interpretable. Changing passage boundaries, labels and retrieval strategy together would leave several explanations for any difference. The query-level rankings can be reconstructed from the benchmark inputs because an improvement in a mean can conceal an important regression. A method that helps most service queries but loses a bank-guarantee exception deserves an inspection of those cases before adoption.

Precision at three divides the number of relevant results among the first three by three. Recall at three divides that count by the total number of relevant passages for the query. A query with one known relevant passage can achieve full recall but only one third precision at this cutoff. Average precision gives credit for the positions of relevant results throughout the evaluated ranking. Normalised discounted cumulative gain at three also rewards early hits, discounting later positions against the best possible ordering of the known relevant items (Manning, Raghavan and Schütze, 2008).

Queries without any labelled relevant passage need special treatment. There is no positive target to rank first, and a zero denominator makes recall undefined. Reporting these cases separately from retrieval means keeps the interpretation clear. They still have expected assessment labels and can expose a more serious error, a confident award of credit where the submission is silent. The evaluation displays how many pairs contribute to each summary so a reader can recognise this difference in denominators.

### Reading agreement and error

Exact classification accuracy is the share of all thirty-six pairs for which the predicted label agrees with the reference. A confusion table distinguishes the direction of disagreement. Grading a full response as partial may create unnecessary follow-up, while awarding full credit to an incomplete instrument can conceal an eligibility issue. The absolute difference between a system vendor score and the score calculated from the reference grades measures the resulting error in points. Ranking order tests whether these differences changed which proposal appeared first or second under the teaching rubric. Each result answers a different practical question.

A manual audit can follow one single-passage case, one case with evidence spread over pages and one deliberately silent response. Recalculating a weighted contribution then tests whether the experiment and the display describe the same decision. This gives a course examiner a direct way to reproduce the analysis and identify the source of a disagreement.

## 7. Results and interpretation

### Reproducing the development benchmark

The evaluation harness produced the following results for rubric version 1.0. Each fictional bid contains eighteen passages. The authored reference identifies 35 relevant passage assignments across 30 positive queries. The six queries with empty relevance sets enter the classification and score evaluation. The lookup scripts and checked-in JSON result are available in the repository linked at the end of this report.

| Bid | Fully met | Partial | Unaddressed | Score / 100 |
| --- | --- | --- | --- | --- |
| Saffron Table | 11 | 1 | 0 | 96.0 |
| Palmyra Kitchens | 5 | 7 | 0 | 70.0 |
| Ember & Grain | 1 | 5 | 6 | 28.5 |

The predicted and reference scores matched for each bid. All three pairwise orderings agreed, giving a mean absolute vendor score error of zero points. Across the 36 requirement assessments, the engine matched the expected 17 full, 13 partial and six unaddressed labels. Accuracy and macro-averaged F1 both reached 1.000 on this development collection. During development, the rules were adjusted for shared-kitchen terminology and for bank-instrument evidence distributed across sentences. The agreement therefore measures reproducibility on a known collection. It cannot serve as an estimate of accuracy on new vendor language.

| Method | Precision@3 | Recall@3 | MAP | nDCG@3 |
| --- | --- | --- | --- | --- |
| BM25 | 0.3444 | 0.9500 | 0.9605 | 0.9616 |
| Hybrid | 0.3444 | 0.9500 | 0.9605 | 0.9616 |

The methods tied on all four retrieval summaries. This experiment demonstrates no measured retrieval gain from adding the ontology. A precision of 0.3444 means 31 of 90 places in the first three results contained a labelled passage. Twenty-seven queries had just one relevant item. Mean recall of 0.95 averages thirty query fractions, each with its own denominator. Pooling all relevant judgements would give 31/35. The remaining missed assignments are concentrated in C1, where additional price evidence falls below the cutoff. In Saffron Table, the main price undertaking ranks first, while another relevant paragraph on page 5, p5c, ranks seventeenth. A correct grade can therefore coexist with incomplete top-three retrieval.

### Two decisions behind the totals

Saffron Table's p4b earns four of the eight points on S4. Its staff have clearance records, but the vendor describes showing them at the entrance on the first service day and explicitly rules out sending copies to the security director beforehand. Every other requirement received full credit. The four-point deduction reconciles the observed score of 96 with the one-hundred-point rubric. The committee question is actionable because it can request an advance submission arrangement and point to the passage that makes timing uncertain.

Palmyra's rate card on page 5, p5a, promises fixed, tax-inclusive category prices. Page 6, p6a, reserves an 8% surcharge if diesel costs rise by more than 10%. Both passages belong to the same submission. The second passage qualifies the earlier offer, leaving C1 with six of twelve points. Ember & Grain's p5a has a different limitation. It offers two lunch prices within one category and limits the price list to sixty days. The same partial grade therefore describes distinct commercial circumstances, which the cited evidence helps a committee distinguish.

### What the experiment can establish

The agreement values describe these authored examples and these relevance judgements. A set of commercial bids obtained independently could use a different ordering, vocabulary and document structure. The authors who develop the fixtures know which distinctions the exercise is intended to teach. Even with expected grades excluded from application inputs, this shared design can make results optimistic. Applying a fixed profile unchanged to unseen proposals is the next test of external validity. A development reference should be maintained separately from a sealed test set used for a final report.

A retrieval error has different costs across requirements. Another paragraph may already establish the same menu service. Overlooking a later price exception can change the conclusion. Recording the individual rank of decisive qualifications, alongside aggregate metrics, would help select a cutoff for a larger pilot. Monitoring an overall ordering alone would conceal this distinction.

Expert review could address two separate uncertainties. Two procurement readers could independently mark evidence and grades, compare disagreements, then agree an adjudicated reference while retaining their original judgements. They could also rate generated clarification questions for factual support, specificity, neutrality and answerability. One concrete criterion for unsupported wording is whether the question presupposes that a particular certificate is expired when the bid only omits an expiry date. The current study supplies a protocol and reproducible development figures. Expert inter-rater agreement and production question quality remain to be measured.

## 8. Security, fairness and hosting

### Public demonstration and a private procurement service

The public deployment hosts the application and the synthetic case for this project. Its data can be examined in the repository and reproduced in an ordinary browser. Default evaluation happens in the browser, keeping the service accessible for a classroom demonstration and avoiding a compulsory external model account. Sharing an application and sharing a particular bid are different operations. A reviewer should inspect what an import, export, screen capture or repository commit contains before sharing it with another party. A locally generated report can still contain sensitive text.

A production service would require a different access model. One defensible architecture places bid intake behind the organisation's identity provider, stores original documents in a private encrypted object store, and records a digest and version for each submission. A processing worker would extract text under a service identity with access to only the assigned procurement. A metadata database would hold requirement versions, evidence coordinates and adjudications. A private search index could store passage representations with tender, bidder and access restrictions applied at query time. Separate reviewer and administrator privileges should cover evidence access and changes to the rubric.

A reviewer should be able to reconstruct what was scored even after a vendor submits an allowed clarification. The system would keep the original version, link the supplementary document and record which authorised person accepted the change. An audit trail could store the requirement profile, algorithm and model version, decision time and reviewed outcome. Logs should minimise unnecessary copies of raw bid text. Retention schedules and deletion duties must cover derived data as well as original files, including embeddings, caches, backups and exported reports. A plain-language process is needed for correcting an error before results are acted on.

Where the EU General Data Protection Regulation applies, purpose limitation, data minimisation, retention and security shape the design. Articles 5, 25 and 32 supply a basis for asking what personal information is necessary, what defaults reduce exposure and what measures suit the risks of processing (European Parliament and Council, 2016). The historical tender mentions personal material such as reference contacts and staff security records. A committee summary usually needs evidence that a record exists and who verified it, while the original can remain in a more restricted store. The controller would still need to determine the applicable law, basis for processing, access roles and retention periods for the particular procurement.

Using a locally hosted language model can reduce the number of parties receiving passages. It also introduces operational work, including capacity planning, model updates, access restrictions and quality evaluation for the language of the bids. A contracted external model could reduce hardware demands but would require a documented decision on permitted fields, provider retention, jurisdiction, transfer terms and the risks of disclosing competitors' information. Either arrangement should send only the relevant bidder's necessary passages and treat each model response as a draft. The classroom deployment offers a public demonstration of the workflow. An institutional installation would require its own security assessment and controls.

### Procedural fairness

Vocabulary choices can favour bidders familiar with the tender's exact phrasing. A smaller caterer might describe equivalent capacity in plain language, in another language or through a photographed record. Training fixtures and query synonyms should include these variations. The interface should allow a reviewer to read original evidence and apply the same clarification standard to vendors in comparable situations. A confidentiality regime should also prevent wording from one bidder's private offer appearing in a question sent to a competitor. Reproducible scores help detect inconsistency, while an appeal or correction route addresses its consequences.

Weighting and mandatory checks require governance before a procurement opens. The present weights express the educational purpose of comparing evidence on multiple dimensions. Changing them after seeing a preferred bidder's score would compromise the interpretation of the order. A sensitivity analysis under predeclared alternatives can show which conclusions are stable. For example, one can reduce the contribution of partly supported claims or examine the set of vendors with complete eligibility papers before applying a price comparison. The governing committee must choose the policy. The software can show how that policy affects the ranking.

## 9. Conclusions and next experiments

This case demonstrates how a requirement can serve simultaneously as a retrieval query, an evidence checklist and a unit of accountability. The twelve weights make it possible to calculate a useful ordering, while the linked passages reveal the assumptions under each contribution. The strongest educational test is to select a disputed commercial or eligibility condition and trace it from the historical source through the synthetic offer, the ranking of evidence, the resulting grade and the committee question. Each step has an identifiable input that another reader can challenge.

A subsequent study should first freeze this profile and collect previously unseen, appropriately authorised material. Independent readers could annotate both supportive and disqualifying passages and adjudicate disputed requirements before evaluating new methods. An explicit challenge set could cover contradictory clauses, dates split across pages, price tables, scanned annexes and equivalent Sinhala, Tamil and English phrasing. A dense encoder could then be compared under the same conditions. The decision to add a vector index or an external language service should follow measured retrieval or review needs and the organisation's obligations to bidders.

## References and project links

Central Bank of Sri Lanka (2024) *Tender for the provision of catering services to the Centre for Banking Studies*, reference 09/04/017/2024/001, 25 February. [Original invitation and annexes](https://www.cbsl.gov.lk/sites/default/files/cbslweb_documents/about/tender_sec_20240225_providing_of_catering_services_to_centre_for_banking_studies_central_bank_of_sri_lanka_e.pdf). Accessed 10 December 2026.

European Parliament and Council (2016) *Regulation (EU) 2016/679*, Official Journal of the European Union, L119, pp. 1–88, arts. 5, 25 and 32. [Official text](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng). Accessed 10 December 2026.

Isaac, A. and Summers, E. (eds) (2009) *SKOS Simple Knowledge Organization System Primer*. W3C Working Group Note, 18 August. [W3C publication](https://www.w3.org/TR/skos-primer/). Accessed 10 December 2026.

Johnson, J., Douze, M. and Jégou, H. (2017) ‘Billion-scale similarity search with GPUs’, arXiv, 1702.08734. [Research paper](https://arxiv.org/abs/1702.08734). Accessed 10 December 2026.

Karpukhin, V., Oguz, B., Min, S., Lewis, P., Wu, L., Edunov, S., Chen, D. and Yih, W. (2020) ‘Dense passage retrieval for open-domain question answering’, *Proceedings of EMNLP 2020*, pp. 6769–6781. [ACL Anthology](https://doi.org/10.18653/v1/2020.emnlp-main.550). Accessed 10 December 2026.

Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S. and Kiela, D. (2020) ‘Retrieval-augmented generation for knowledge-intensive NLP tasks’, *Advances in Neural Information Processing Systems*, 33, pp. 9459–9474. [Proceedings](https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html). Accessed 10 December 2026.

Manning, C.D., Raghavan, P. and Schütze, H. (2008) *Introduction to Information Retrieval*. Cambridge University Press, chapter 8. [Open textbook](https://nlp.stanford.edu/IR-book/). Accessed 10 December 2026.

Robertson, S. and Zaragoza, H. (2009) ‘The probabilistic relevance framework: BM25 and beyond’, *Foundations and Trends in Information Retrieval*, 3(4), pp. 333–389. [Publisher record](https://doi.org/10.1561/1500000019). Accessed 10 December 2026.

Project resources. [Source and test data](https://github.com/senavirathne/Intelligent-Procurement-Proposal-Evaluation-System). [Presentation and speaker notes](https://github.com/senavirathne/Intelligent-Procurement-Proposal-Evaluation-System/tree/main/coursework/presentation). [Hosted dashboard](https://tenderlens-cbs-catering.wanderingjive2.chatgpt.site).
