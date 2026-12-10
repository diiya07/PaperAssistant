"""A deliberately diverse corpus of synthetic papers (original text, not copied from real papers).

Each entry has the paper text and what the system SHOULD detect. tests/test_corpus.py checks all of them,
and scripts/evaluate_corpus.py prints a report for any folder of your own papers.
"""

IEEE = """Anomaly Detection in Smart Grid Data Using a Stacked LSTM Autoencoder
Maria Fernandez1, John K. Okafor2, and Li Wei1
1Department of Electrical Engineering, Northfield Institute of Technology
2Energy Systems Laboratory, Westbrook University
IEEE Transactions on Smart Systems, vol. 14, no. 3, pp. 211-220, 2021

Abstract—Detecting abnormal electricity consumption is important for fault prevention and fraud control in smart grids. This paper proposes a stacked LSTM autoencoder that learns normal load patterns and flags large reconstruction errors. We evaluate the approach on the Pecan Street dataset and compare it with isolation forest and one-class SVM baselines. The proposed model reaches an F1 score of 0.92 and a recall of 94.1%, outperforming both baselines.
Index Terms—anomaly detection, smart grid, LSTM, autoencoder

I. INTRODUCTION
Smart meters record household consumption every few minutes, producing large volumes of time series data. Utilities want to find abnormal patterns that indicate faults, theft or unusual events. Manual inspection is impossible at this scale. This paper addresses the problem of unsupervised anomaly detection in smart meter data. Our contributions are a new autoencoder design, a thorough evaluation and an analysis of failure cases.

II. RELATED WORK
Statistical methods such as moving averages were used in early systems. Machine learning approaches including isolation forest and one-class SVM improved detection but need careful feature engineering. Recurrent networks can model temporal dependencies directly.

III. PROPOSED METHOD
A. Data Preparation
We use the Pecan Street dataset, which contains hourly readings from 722 homes over one year. Readings were normalised and split into windows of 24 hours.
B. Model Architecture
The encoder stacks two LSTM layers and compresses each window into a small latent vector. The decoder mirrors the encoder and reconstructs the window. A window is flagged as anomalous when its reconstruction error exceeds a threshold chosen on validation data.

IV. EXPERIMENTAL RESULTS
The autoencoder achieves an F1 score of 0.92 on the test set. The isolation forest baseline reaches an F1 score of 0.81 and the one-class SVM reaches 0.77. Recall of the proposed model is 94.1%, while precision is 90.3%. Most false alarms occur during holidays when consumption patterns change.

V. CONCLUSION
We presented a stacked LSTM autoencoder for smart grid anomaly detection that outperforms classical baselines. The method is limited to hourly data and was evaluated on a single dataset. In future work we plan to test lower sampling rates and to add explanations for each alarm.

REFERENCES
[1] F. Liu, K. Ting and Z. Zhou, "Isolation forest," in Proc. ICDM, 2008.
[2] S. Hochreiter and J. Schmidhuber, "Long short-term memory," Neural Computation, 1997.
"""

CLINICAL = """Effect of Early Mobilisation on Recovery After Hip Surgery: A Randomised Controlled Trial
Ahmed Khan, Sarah Collins and Daniel Moreau
Division of Orthopaedics, St. Mary's Hospital, London
Received 14 March 2022; accepted 2 August 2022

ABSTRACT
Background: Delayed mobilisation after hip surgery is associated with complications and longer hospital stays.
Methods: We randomised 1,240 patients undergoing hip surgery to early mobilisation within 12 hours or standard care.
Results: Early mobilisation reduced hospital stay by 2.1 days (95% CI 1.6 to 2.6; p < 0.001). The hazard ratio for complications was 0.72.
Conclusions: Early mobilisation is safe and shortens recovery.
Keywords: hip surgery, mobilisation, randomised trial

1. Introduction
Hip fractures are common in older adults and often require surgery. Prolonged bed rest increases the risk of pneumonia and blood clots. Guidelines recommend early mobilisation but evidence from randomised trials is limited. This trial investigates whether mobilisation within 12 hours improves recovery.

2. Methods
2.1 Participants
We recruited adults aged 65 or older at three hospitals between 2019 and 2021. Patients with severe dementia were excluded.
2.2 Outcomes
The primary outcome was length of hospital stay. Secondary outcomes were complications within 30 days.
2.3 Statistical analysis
Differences were tested with a t-test and Cox regression. A p-value below 0.05 was considered significant.

3. Results
Of 1,240 randomised patients, 1,198 completed follow-up. Mean hospital stay was 7.4 days in the early group and 9.5 days in the control group (p < 0.001). The hazard ratio for complications was 0.72 (95% CI 0.61 to 0.85). No serious adverse events were linked to mobilisation.

4. Discussion
Our findings support earlier observational studies. The benefit was largest in patients under 80.
4.1 Limitations
The trial was not blinded and took place in urban hospitals only. Long-term outcomes beyond 30 days were not measured.

5. Conclusions
Early mobilisation after hip surgery shortened hospital stay and reduced complications. Future trials should include rural hospitals and longer follow-up.

Funding
This study was funded by a national health research grant.
Conflicts of interest
None declared.

References
1. Smith J, et al. Mobilisation after fracture surgery. BMJ 2018.
"""

SOCIAL = """Remote Work and Employee Wellbeing: Evidence from a Cross-Sectional Survey in India
Neha Verma and Rohan Mehta
Department of Management Studies, Riverside University
2023

Abstract
This study examines how remote work intensity relates to employee wellbeing in the Indian IT sector. Data were collected from 412 employees through an online questionnaire. Regression analysis shows that moderate remote work is associated with higher wellbeing, while full-time remote work is not. The findings suggest that organisations should offer flexible hybrid arrangements.

1. Introduction
Remote work expanded rapidly after 2020 and many firms now keep hybrid policies. Managers worry about isolation and burnout among distributed teams. The purpose of this study is to understand how the amount of remote work affects wellbeing. We contribute evidence from a large emerging market.

2. Literature Review and Hypotheses
Job demands and resources theory suggests that autonomy improves wellbeing while isolation harms it. Earlier studies in Western countries report mixed findings. We therefore hypothesise that moderate remote work has the strongest positive association.

3. Research Design
3.1 Sample and procedure
We surveyed 412 employees from eight firms using an online questionnaire. Participation was voluntary and anonymous.
3.2 Measures
Wellbeing was measured with a validated scale (Cronbach's alpha = 0.87). Remote work intensity was the share of days worked from home.

4. Findings
The regression coefficient for moderate remote work was β = 0.34 (p < 0.01). The model explained R2 = 0.41 of the variance in wellbeing. Full-time remote work showed no significant effect.

5. Discussion
The results support the hypothesis that flexibility matters more than location. Employees valued autonomy but missed informal contact with colleagues.

6. Limitations and Future Research
The sample is limited to a single industry and relies on self-reported data. Future research should use longitudinal designs and include other sectors.

7. Conclusion
Moderate remote work is associated with the highest wellbeing. Organisations should design hybrid policies that protect social contact.

References
Bakker, A. and Demerouti, E. (2007). The job demands-resources model. Journal of Managerial Psychology.
"""

SURVEY = """A Survey of Explainable Artificial Intelligence Methods for Healthcare
Priyanka Desai and Thomas Becker
Institute of Medical Informatics, Lakeview University
2022

Abstract
Machine learning models are increasingly used in clinical decision support, but their predictions are often hard to interpret. This survey reviews explanation methods for healthcare and organises them into a taxonomy. We discuss evaluation practices and highlight open challenges for trustworthy deployment.

1 Introduction
Hospitals deploy predictive models for diagnosis, triage and risk scoring. Clinicians need to understand why a model makes a recommendation before they can trust it. This survey reviews the literature on explainable artificial intelligence in healthcare. We cover more than one hundred studies published in the last decade.

2 Background and Taxonomy
Explanation methods can be grouped by when they are applied, by their scope and by their output format. Intrinsic methods build interpretability into the model, while post-hoc methods explain a trained model.

3 Post-hoc Explanation Methods
Feature attribution methods such as SHAP and LIME estimate the contribution of each input. Saliency maps highlight image regions that influence a prediction. Counterfactual explanations describe the smallest change that would alter an outcome.

4 Applications in Clinical Practice
Explanations have been used in radiology, pathology and intensive care. Several studies report that explanations increase clinician trust, while others find that they can create over-reliance.

5 Open Challenges and Future Directions
Evaluation of explanations remains an open problem because ground truth is rarely available. Future research should involve clinicians in the design of explanation interfaces. Another open question is how to explain models trained on multimodal data.

6 Conclusion
Explainable methods are becoming essential for clinical machine learning. Better evaluation standards are needed before they can be adopted widely.

References
[1] S. Lundberg and S. Lee. A unified approach to interpreting model predictions. NeurIPS, 2017.
"""

THEORY = """On the Convergence of Stochastic Gradient Descent with Adaptive Step Sizes
Elena Petrova and Marcus Lindqvist
Faculty of Mathematics, Aldermoor University

Abstract
We study the convergence of stochastic gradient descent (SGD) when the step size is adapted using a running estimate of the gradient variance. For smooth strongly convex objectives we prove a linear convergence rate up to a noise floor, and for non-convex objectives we prove convergence to a stationary point. Our analysis requires weaker assumptions than classical results.

1. Introduction
Stochastic gradient descent is the workhorse of large scale optimisation. Its performance depends strongly on the choice of step size, which is usually tuned by hand. This paper addresses the problem of choosing step sizes automatically with provable guarantees. We analyse a simple rule based on the observed variance of stochastic gradients.

2. Preliminaries
Throughout, f denotes a differentiable function with Lipschitz continuous gradient. We write mu for the strong convexity constant and L for the smoothness constant. Stochastic gradients are unbiased with bounded variance.

3. Main Results
Theorem 1. Let f be L-smooth and mu-strongly convex. Then the expected error of SGD with adaptive step sizes decreases linearly until it reaches a noise floor proportional to the gradient variance.
Theorem 2. For non-convex smooth objectives the expected squared gradient norm converges to zero at a sublinear rate.

4. Proofs
Proof of Theorem 1. We start from the descent lemma and take expectations over the sampling noise. Combining the resulting recursion with the step size rule yields the claimed contraction factor.

5. Discussion
Our bounds match known lower bounds up to constants. A limitation of the analysis is that it assumes bounded gradient noise. It remains open whether this assumption can be removed.

References
[1] H. Robbins and S. Monro. A stochastic approximation method. Annals of Mathematical Statistics, 1951.
"""

ESSAY = """The Vernacular Press and the Making of Public Opinion in Colonial Bengal
Anirban Chatterjee
Department of History, Eastbrook College

The vernacular press of nineteenth century Bengal did not simply report events; it created a public that argued about them. Newspapers printed in Bengali travelled along rail lines and river routes, and their columns were read aloud in village courtyards and city reading rooms. This essay argues that the press turned private grievances into shared political language.

Early editors worked under constant pressure from colonial censorship. Licensing rules and fines forced many of them to adopt indirect styles, relying on satire, allegory and quotation. Readers learned to decode these strategies, and the act of interpretation itself became a form of political participation.

Letters to the editor were central to this process. Teachers, clerks and small landowners used them to debate taxation, education and social reform. The editors selected, shortened and sometimes invented these letters, so the printed debate cannot be read as a transparent record of opinion.

At the same time, literacy remained limited, and the audience of the press was narrower than its rhetoric claimed. Women and lower caste readers appear in the sources mostly as subjects of discussion. Their own voices are recoverable only through fragments such as petitions and reading society minutes.

The essay concludes that the vernacular press should be studied as an arena of negotiation rather than as a mirror of public opinion. Its power lay in the habits of reading and argument it cultivated, which outlasted individual newspapers and shaped later nationalist politics.
"""

THESIS = """Design and Implementation of a Low-Cost IoT Based Soil Moisture Monitoring System
A Thesis Submitted in Partial Fulfilment of the Requirements for the Degree of Master of Technology
by
Rajesh Kumar Singh
Department of Electronics Engineering, Hillcrest Institute of Technology
June 2022

ABSTRACT
Farmers often irrigate on fixed schedules because they cannot measure soil moisture cheaply. This thesis presents a low-cost wireless soil moisture monitoring system built on the ESP32 microcontroller. The system was deployed on a vegetable farm for ten weeks and reduced water use by 23% compared with the fixed schedule.

CHAPTER 1: INTRODUCTION
1.1 Background of the Study
Agriculture consumes most of the freshwater used worldwide. Precision irrigation can reduce waste but commercial sensors are expensive for small farms.
1.2 Problem Statement
Small farmers lack affordable tools to decide when to irrigate. This thesis addresses the problem of building a sensor network that costs less than ten dollars per node.

CHAPTER 2: LITERATURE REVIEW
Earlier systems used capacitive sensors with cellular gateways. Their cost and power use limited adoption in rural areas. LoRa based designs improved range but required specialised gateways.

CHAPTER 3: RESEARCH METHODOLOGY
3.1 Hardware Design
Each node combines an ESP32 board, a capacitive moisture sensor and a small solar panel. Nodes send readings to a cloud dashboard every thirty minutes.
3.2 Calibration
Sensors were calibrated against oven dried soil samples taken from the same field.

CHAPTER 4: RESULTS AND DISCUSSION
Calibrated readings agreed with laboratory measurements with an RMSE of 2.1%. The farm used 23% less water during the trial while yields remained similar. Battery life exceeded five weeks per charge.

CHAPTER 5: CONCLUSION AND RECOMMENDATIONS
The system provides accurate soil moisture data at low cost. The trial covered a single farm and one crop type, so the results should be confirmed elsewhere. Future work will add automatic valve control and test other soil types.

BIBLIOGRAPHY
[1] A. Kumar and S. Rao. Low-cost sensors for irrigation. Journal of Agricultural Engineering, 2019.

APPENDIX A: CIRCUIT DIAGRAM
The circuit diagram of the sensor node is shown in this appendix.
"""

ARXIV = """Efficient Long-Context Summarization with Sparse Attention Transformers
Aarav Shah
Chloe Martin
Ivan Petrov
Example AI Laboratory
arXiv:2403.01234v2 [cs.CL] 12 Mar 2024

Abstract
Transformers struggle with long documents because attention cost grows quadratically with input length. We propose SparseSum, a Transformer that combines local windows with a small set of global tokens. We evaluate on the arXiv dataset and the PubMed dataset and report a ROUGE-1 of 46.2 with three times lower memory use than a dense baseline.

1 Introduction
Summarising scientific articles requires reading inputs of many thousands of tokens. Dense attention models cannot process such inputs on a single GPU. This work addresses the problem of efficient long document summarisation. Our main contribution is a sparse attention pattern that preserves quality.

2 Related Work
Sparse attention patterns such as sliding windows and global tokens have been used in language modelling. Encoder decoder models such as BART and T5 are widely used for summarisation but were designed for short inputs.

3 Method
3.1 Sparse Attention
Each token attends to a local window and to a fixed set of global tokens. The global tokens are selected using a learned scoring function.

4 Experiments
4.1 Datasets and Baselines
We evaluate on the arXiv dataset and the PubMed dataset, which contain long scientific articles with abstracts as references. Baselines include a dense Transformer and a BART model with truncated input.
4.2 Main Results
SparseSum reaches a ROUGE-1 of 46.2 on the arXiv dataset and 45.1 on PubMed. The dense Transformer reaches ROUGE-1 of 44.0 on arXiv but needs three times more memory. ROUGE-L follows the same trend.

5 Limitations
We only evaluate on English scientific articles. The global token selection adds a small training overhead.

6 Conclusion
SparseSum makes long document summarisation practical on modest hardware. Future work will explore multilingual documents and longer inputs.

References
[1] M. Lewis et al. BART: Denoising sequence-to-sequence pre-training. ACL 2020.

A Additional Results
Table 4 reports ROUGE-2 scores for all models on both datasets.
"""

AGRI = """Effect of Drying Temperature on the Antioxidant Content of Moringa Leaves
Fatima Noor, Ibrahim Hassan, and Grace Mwangi
Department of Food Science, Greenfield University
Published 2020

Abstract: Moringa leaves are rich in antioxidants, but drying can reduce their content. We dried leaves at 40, 60 and 80 degrees Celsius and measured total phenolic content. Drying at 60 degrees retained the most antioxidants (p < 0.05).

1. INTRODUCTION
Moringa is widely grown in tropical regions and its leaves are used as food and medicine. Fresh leaves spoil quickly, so drying is the most common preservation method. High temperatures can destroy sensitive compounds. This study investigates how drying temperature affects antioxidant retention.

2. MATERIALS AND METHODS
2.1. Sample collection
Fresh leaves were collected from 30 trees in a single orchard and washed with distilled water.
2.2. Drying and analysis
Leaves were dried in a hot air oven at three temperatures. Total phenolic content was measured with the Folin-Ciocalteu method.
2.3. Statistical analysis
Results were analysed with one-way ANOVA and differences were considered significant at p < 0.05.

3. RESULTS AND DISCUSSION
Leaves dried at 60 degrees retained 18% more phenolic compounds than leaves dried at 80 degrees (p < 0.05). Drying at 40 degrees took too long and allowed some spoilage. These results agree with earlier reports on tropical leaves.

4. CONCLUSIONS
Drying at 60 degrees gives the best balance between antioxidant retention and drying time. Only one variety of moringa was tested, which limits generalisation.

ACKNOWLEDGEMENTS
The authors thank the university laboratory staff.

REFERENCES
[1] L. Fahey. Moringa oleifera: a review of the medical evidence. Trees for Life Journal, 2005.
"""

LETTER = """A Simple Test for Detecting Cracks in Concrete Beams Using Smartphone Audio
Vikram Rao and Sunita Joshi

Concrete beams develop hidden cracks that reduce load capacity. Inspecting them usually requires expensive equipment. We tested whether a smartphone microphone can detect cracks by recording the sound of a tap on the surface.

We tapped twenty beams with and without cracks and recorded the audio. A simple spectral feature separated cracked from intact beams in 18 of 20 cases. The two errors were beams with very fine cracks.

The method is cheap and fast but was tested only on laboratory beams of one size. Field conditions with traffic noise may reduce accuracy. We plan to test the approach on bridge decks next year.
"""

SPANISH = """Impacto del Teletrabajo en la Productividad de las Pequeñas Empresas en México
Laura Gómez y Carlos Ramírez
Facultad de Economía, Universidad del Valle
2021

Resumen
Este estudio analiza el efecto del teletrabajo en la productividad de las pequeñas empresas mexicanas. Se aplicó una encuesta a 230 empresas durante el año 2020. Los resultados muestran que las empresas con teletrabajo parcial aumentaron su productividad en un 12%.

1. Introducción
El teletrabajo creció de forma acelerada durante la pandemia. Las pequeñas empresas enfrentaron dificultades tecnológicas y organizativas. Este trabajo analiza si el teletrabajo mejoró la productividad en ese contexto.

2. Metodología
Se diseñó un cuestionario con preguntas sobre horas trabajadas, ventas y uso de tecnología. La muestra incluyó 230 empresas de cinco estados. Los datos se analizaron mediante regresión lineal.

3. Resultados
Las empresas con teletrabajo parcial reportaron un aumento promedio de productividad del 12%. Las empresas con teletrabajo total no mostraron diferencias significativas. El efecto fue mayor en empresas con acceso estable a internet.

4. Conclusiones
El teletrabajo parcial puede mejorar la productividad de las pequeñas empresas. El estudio tiene limitaciones porque la muestra es pequeña y se basa en respuestas voluntarias. Futuras investigaciones deberían incluir más regiones.

Referencias
[1] A. Bloom. Does working from home work? Quarterly Journal of Economics, 2015.
"""


def _messy_pdf() -> str:
    """Simulates raw PDF extraction: running headers, page numbers, split headings, hyphenation, captions, tables."""
    body = """Neural Style Transfer for Real-Time Video Stylisation
Wang Jun, Amelia Brooks and Hiro Tanaka
Department of Computer Science, Eastgate University
2022

Abstract
Neural style transfer can repaint images in the style of famous artworks, but applying it to video is slow and produces ﬂicker. We present a feed-forward network that stylises video in real time while keeping consecutive frames consistent. Our model runs at 38 frames per second and reduces ﬂicker by 41% compared with per-frame stylisation.

1
Introduction
Artists and developers want to apply painting styles to video without long rendering times. Early optimisation based methods take minutes per image. Feed-forward networks are much faster but treat every frame independently, which causes visible ﬂicker between frames. This paper addresses the problem of fast and temporally consistent video style transfer.

2
Related Work
Gatys and colleagues introduced optimisation based style trans-
fer using features from a convolutional network. Johnson and colleagues later trained feed-forward networks that produce a stylised image in a single pass. Video methods add optical ﬂow to enforce consistency but are expensive.

3
Method
Our network takes the current frame and the previous stylised frame as input. A temporal loss penalises differences between warped consecutive outputs. The network is trained on the Videvo dataset with a mixture of style and content losses.
Fig. 2. Architecture of the proposed network.
Model Speed (fps) Flicker
Per-frame 61 1.00
Ours 38 0.59
4
Experiments
We compare our model with per-frame stylisation and an optical ﬂow based method on the Videvo dataset. Our model runs at 38 frames per second, while the optical ﬂow method runs at 3 frames per second. Flicker is reduced by 41% relative to per-frame stylisation. In a user study, 72% of participants preferred our videos.

5
Conclusion
We presented a real-time video style transfer network with consistent frames. The model was trained on a single dataset and may not generalise to fast camera motion. Future work will study longer sequences and interactive control.

References
[1] L. Gatys, A. Ecker and M. Bethge. Image style transfer using convolutional neural networks. CVPR 2016.
"""
    out, page = [], 1
    lines = body.split("\n")
    for i, ln in enumerate(lines):
        if i and i % 9 == 0:                       # a page break every few lines
            out += ["", f"Journal of Visual Computing, Vol. 12 ({2022})", str(page), ""]
            page += 1
        out.append(ln)
    return "\n".join(out)


CORPUS = [
    dict(name="ieee_anomaly", text=IEEE, expect=dict(
        structure=True, sections={"abstract", "introduction", "related_work", "methodology", "results", "conclusion"},
        title="Anomaly Detection in Smart Grid", authors=["Maria Fernandez", "Li Wei"], year=2021,
        datasets=["Pecan Street"], models=["LSTM", "SVM"], metric_values=[("F1", "0.92")], gaps=True, problem=True)),
    dict(name="clinical_trial", text=CLINICAL, expect=dict(
        structure=True, sections={"abstract", "introduction", "methodology", "results", "discussion", "limitations", "conclusion"},
        title="Effect of Early Mobilisation", authors=["Ahmed Khan", "Daniel Moreau"], year=2022,
        sample="1,240 patients", study_type="randomi", metrics=["hazard ratio", "p-value"], models=["Cox", "t-test"], gaps=True)),
    dict(name="social_survey", text=SOCIAL, expect=dict(
        structure=True, sections={"abstract", "introduction", "related_work", "methodology", "results", "limitations", "conclusion"},
        title="Remote Work and Employee Wellbeing", authors=["Neha Verma", "Rohan Mehta"], year=2023,
        sample="412 employees", study_type="survey", metrics=["cronbach", "r2"], gaps=True, problem=True)),
    dict(name="literature_survey", text=SURVEY, expect=dict(
        structure=True, sections={"abstract", "introduction", "future_work", "conclusion"},
        title="A Survey of Explainable", authors=["Priyanka Desai", "Thomas Becker"], year=2022,
        study_type="review", gaps=True)),
    dict(name="math_theory", text=THEORY, expect=dict(
        structure=True, sections={"abstract", "introduction", "results", "discussion"},
        title="On the Convergence of Stochastic", authors=["Elena Petrova", "Marcus Lindqvist"],
        models=["SGD"], gaps=True, problem=True)),
    dict(name="humanities_essay", text=ESSAY, expect=dict(
        structure=False, title="The Vernacular Press", authors=["Anirban Chatterjee"])),
    dict(name="thesis", text=THESIS, expect=dict(
        structure=True, sections={"abstract", "introduction", "related_work", "methodology", "results", "conclusion"},
        title="Design and Implementation of a Low-Cost IoT", authors=["Rajesh Kumar Singh"], year=2022,
        metrics=["rmse"], gaps=True, problem=True)),
    dict(name="arxiv_ml", text=ARXIV, expect=dict(
        structure=True, sections={"abstract", "introduction", "related_work", "methodology", "results", "limitations", "conclusion"},
        title="Efficient Long-Context Summarization", authors=["Aarav Shah", "Ivan Petrov"], year=2024,
        datasets=["PubMed", "arXiv"], models=["Transformer", "BART"], metrics=["rouge-1"], gaps=True, problem=True)),
    dict(name="agri_inline_abstract", text=AGRI, expect=dict(
        structure=True, sections={"abstract", "introduction", "methodology", "results", "conclusion"},
        title="Effect of Drying Temperature", authors=["Fatima Noor", "Grace Mwangi"], year=2020,
        models=["ANOVA"], metrics=["p-value"], gaps=True, problem=True)),
    dict(name="short_letter_no_headings", text=LETTER, expect=dict(
        structure=False, title="A Simple Test for Detecting Cracks", authors=["Vikram Rao", "Sunita Joshi"], gaps=True)),
    dict(name="spanish_paper", text=SPANISH, expect=dict(
        structure=True, sections={"abstract", "introduction", "methodology", "results", "conclusion"},
        title="Impacto del Teletrabajo", authors=["Laura Gómez", "Carlos Ramírez"], year=2021,
        problem=True, gaps=True, sample="230")),
    dict(name="messy_pdf_extraction", text=_messy_pdf(), expect=dict(
        structure=True, sections={"abstract", "introduction", "related_work", "methodology", "results", "conclusion"},
        title="Neural Style Transfer for Real-Time", authors=["Wang Jun", "Hiro Tanaka"], year=2022,
        datasets=["Videvo"], gaps=True, problem=True, clean=["style transfer"], not_in_text=["trans-\nfer", "Journal of Visual Computing, Vol. 12 (2022)"])),
]
