"""HELD-OUT papers: written after the rules were tuned on tests/corpus.py, in styles the rules never saw.
The score on this set before any fixes is the honest estimate of how well the system generalises."""

CHEM = """Photocatalytic Degradation of Methylene Blue Using Zinc Oxide Nanoparticles: Effect of pH and Catalyst Loading
Sana Iqbal,a Pedro Alvarez,b and Ming Zhao a
a School of Chemical Sciences, Lakeside University
b Institute of Materials Research, Northern Polytechnic
Received: 3 January 2019 / Accepted: 20 March 2019

Abstract
Dye pollution from textile effluents is a serious environmental problem. Zinc oxide nanoparticles were synthesised by a sol-gel method and used to degrade methylene blue under ultraviolet light. Degradation reached 96% within 90 minutes at pH 10 with a catalyst loading of 1.0 g/L.

1. Introduction
Textile industries discharge large volumes of coloured wastewater into rivers. Conventional treatment removes colour poorly and produces sludge. Photocatalysis with semiconductor nanoparticles can mineralise dyes completely. This work investigates how pH and catalyst loading affect the degradation of methylene blue.

2. Experimental
2.1 Synthesis of ZnO nanoparticles
Zinc acetate was dissolved in ethanol and mixed with sodium hydroxide under stirring. The gel was dried and calcined at 450 degrees Celsius for two hours.
2.2 Photocatalytic tests
Solutions of methylene blue were irradiated with a mercury lamp and sampled every 15 minutes. Concentration was measured with a UV-visible spectrophotometer.

3. Results and Discussion
3.1 Effect of pH
Degradation increased with pH and reached 96% at pH 10 after 90 minutes. At acidic pH the nanoparticle surface is positively charged and repels the cationic dye less effectively. Higher catalyst loading improved the rate up to 1.0 g/L, beyond which light scattering reduced efficiency.

4. Summary
Zinc oxide nanoparticles degraded methylene blue efficiently under ultraviolet light at alkaline pH. Only one dye was tested, so the results may not apply to other pollutants. Further work should test visible light and real wastewater.

Acknowledgements
The authors thank the central laboratory for instrument access.

References
[1] M. Hoffmann, S. Martin, W. Choi and D. Bahnemann. Environmental applications of semiconductor photocatalysis. Chem. Rev. 1995.
"""

ACM = """FastLog: Low-Latency Durable Logging for Multi-Core Databases
Tomasz Kowalski
University of Westbrook
Hannah Lee
Pacific Systems Lab
ABSTRACT
Durable logging is a bottleneck for transaction processing on multi-core machines. FastLog is a logging design that removes the central lock and uses per-core buffers with epoch-based flushing. On the TPC-C benchmark FastLog improves throughput by 2.4x and reduces 99th percentile latency by 61% over a state-of-the-art baseline.
CCS CONCEPTS
• Information systems → Database transaction processing; • Software and its engineering → Concurrency control.
KEYWORDS
logging, durability, transactions
ACM Reference Format:
Tomasz Kowalski and Hannah Lee. 2023. FastLog: Low-Latency Durable Logging for Multi-Core Databases. In Proceedings of SIGMOD '23. ACM, New York, NY, USA, 14 pages.

1 INTRODUCTION
Modern servers have dozens of cores, yet most databases write their log through a single shared buffer. The shared buffer becomes a point of contention that limits throughput. This paper addresses the problem of scaling durable logging with the number of cores. We present FastLog and evaluate it against two production-grade systems.

2 BACKGROUND
Write-ahead logging guarantees durability by persisting log records before a transaction commits. Group commit amortises flush cost but adds latency.

3 DESIGN
3.1 Per-core buffers
Each core appends records to a private buffer without taking locks. A background thread assigns epochs and flushes buffers in epoch order to preserve recovery semantics.

4 EVALUATION
We run the TPC-C benchmark on a 64-core server with NVMe storage. FastLog reaches 2.4x the throughput of the baseline and cuts 99th percentile latency by 61%. The benefit grows with the number of cores.

5 DISCUSSION
Epoch-based flushing adds a small recovery delay. Our evaluation covers a single hardware platform, so results on other storage devices may differ.

6 CONCLUSION
FastLog removes the central logging bottleneck and scales to many cores. Future work includes support for distributed transactions.

ACKNOWLEDGMENTS
We thank the anonymous reviewers.

REFERENCES
[1] C. Mohan et al. ARIES: a transaction recovery method. ACM TODS, 1992.
"""

PSYCH = """Mindfulness Training Reduces Test Anxiety in Undergraduate Students
Priya Nair, Jacob Stein, & Olivia Brown
Department of Psychology, Hawthorn University

Abstract
Test anxiety harms academic performance. In this experiment, 96 undergraduate students were randomly assigned to a mindfulness training group or a waitlist control group. Anxiety was lower in the mindfulness group after training, t(94) = 3.12, p = .002.

Introduction
Many students experience intense anxiety before examinations. Anxiety consumes working memory and lowers scores. Mindfulness practices may help students notice worry without reacting to it. We tested whether a short mindfulness course reduces test anxiety.

Method
Participants
Ninety-six undergraduate students (N = 96) were recruited from introductory courses and received course credit.
Procedure
Students were randomly assigned to eight weekly mindfulness sessions or to a waitlist. Anxiety was measured before and after the course with a standard questionnaire.

Results
Students in the mindfulness group reported significantly lower anxiety than controls after training, t(94) = 3.12, p = .002. The groups did not differ before training.

General Discussion
The findings suggest that brief mindfulness training can reduce test anxiety. The effect was moderate and consistent across courses.

Limitations
Participants were volunteers from a single university and anxiety was self-reported. The study did not measure examination grades.

References
Kabat-Zinn, J. (1990). Full catastrophe living. Delta.
"""

BUSINESS = """Digital Transformation at a Mid-Sized Retail Chain: A Case Study
Karan Malhotra
Business School, Crestview University
2021

Abstract
This case study describes how a mid-sized retail chain adopted digital tools over three years. We trace decisions about e-commerce, inventory systems and staff training. The company improved online sales but struggled with organisational resistance.

Introduction
Retailers face pressure from online competitors and changing customer habits. Many mid-sized firms lack the resources of large chains and must choose their investments carefully. This case examines the choices made by one regional retailer and their consequences.

Case Description
The company operated forty stores and had no online presence in 2018. Management first launched a basic web shop and then integrated it with store inventory. Staff received training in new point-of-sale tools.

Analysis
Online sales reached 18% of revenue by the third year. Integration of inventory data reduced stock-outs but required costly changes to supplier contracts. Employees resisted new routines until managers involved them in design decisions.

Recommendations
Firms in similar positions should start with inventory integration before launching new channels. Managers should involve front-line staff early and measure customer satisfaction regularly.

Conclusion
Digital transformation succeeded where technology choices were matched by organisational change.

References
Westerman, G. et al. (2014). Leading digital. Harvard Business Review Press.
"""

FRENCH = """Effets de l'Activité Physique sur la Santé Mentale des Adolescents en France
Camille Dubois et Julien Moreau
Laboratoire de Psychologie, Université de Lyon
2020

Résumé
Cette étude examine l'effet de l'activité physique sur la santé mentale des adolescents. Un questionnaire a été administré à 540 adolescents dans douze collèges. Les résultats montrent que les adolescents actifs déclarent moins de symptômes d'anxiété.

1. Introduction
La santé mentale des adolescents est devenue une préoccupation majeure de santé publique. L'activité physique est connue pour ses effets bénéfiques sur l'humeur. Cet article analyse cette relation dans le contexte français.

2. Méthodes
Un questionnaire a été distribué à 540 adolescents âgés de 12 à 15 ans. Les données ont été analysées par régression logistique.

3. Résultats
Les adolescents pratiquant au moins trois heures de sport par semaine présentent moins de symptômes d'anxiété (p < 0,05). L'effet est plus marqué chez les filles.

4. Discussion
Ces résultats confirment les travaux antérieurs. Toutefois, les données sont déclaratives et ne permettent pas d'établir une causalité.

5. Conclusion
L'activité physique régulière est associée à une meilleure santé mentale. Des recherches futures devraient suivre les mêmes élèves dans le temps.

Références
[1] World Health Organization. Physical activity and young people. 2010.
"""

CASE_REPORT = """Spontaneous Regression of a Pulmonary Nodule After Antibiotic Therapy: A Case Report
Rahul Menon and Elisa Ferrari
Department of Respiratory Medicine, Riverbend Hospital
2022

Abstract
We report a 54-year-old man with a solitary pulmonary nodule that regressed completely after a course of antibiotics. Infectious nodules can mimic cancer and unnecessary surgery may be avoided with short-interval imaging.

Introduction
Solitary pulmonary nodules are common incidental findings on chest imaging. Most guidelines recommend follow-up scans or biopsy depending on size and risk. Infectious causes are less often considered but can resolve with treatment.

Case Presentation
A 54-year-old man presented with a mild cough and a 14 mm nodule in the right upper lobe on computed tomography. He had no history of smoking. He received a two-week course of antibiotics for suspected infection. A repeat scan after six weeks showed complete resolution of the nodule.

Discussion
Complete regression of a nodule after antibiotics suggests an infectious cause. Because this is a single case, the finding cannot be generalised. Short-interval imaging before invasive procedures may be reasonable in low-risk patients.

Conclusion
Clinicians should consider infection in low-risk patients with new nodules. Larger studies are needed to define which patients benefit from a trial of antibiotics.

References
1. Gould M, et al. Evaluation of individuals with pulmonary nodules. Chest 2013.
"""

NATURE = """Rapid Adaptation of Soil Microbes to Experimental Warming
Elena Rossi, Kwame Mensah, Hye-jin Park and David Miller
Max Hartmann Institute for Terrestrial Microbiology

Soil microbes drive global carbon cycling, yet how quickly they adapt to warming is unknown. Here we show, using a 12-year field warming experiment, that microbial communities in heated plots evolved higher thermal tolerance within five years. Warming-adapted communities respired 18% less carbon per unit biomass, which weakens the predicted positive climate feedback.

Introduction
Warming accelerates microbial respiration and releases soil carbon to the atmosphere. Models usually assume that microbes respond identically over time. Evidence from laboratory studies suggests that communities can adapt, but long-term field tests are rare.

Results
Heated plots showed a 2.1 degree increase in thermal optimum compared with controls after five years. Respiration per unit biomass fell by 18% in warmed plots (P < 0.01). Genomic data revealed shifts towards taxa with heat-stable enzymes.

Discussion
Our results indicate that adaptation can partly offset warming-driven carbon loss. The experiment covers a single temperate forest, and tropical soils may respond differently. Longer records will be needed to test whether adaptation continues.

Methods
Field site and warming. Plots were warmed by 4 degrees Celsius using buried heating cables. Soil samples were collected annually from 2008 to 2020.
Respiration assays. Respiration was measured at five temperatures in the laboratory.

References
1. Bradford, M. A. et al. Thermal adaptation of soil microbial respiration. Ecol. Lett. 2008.
"""

HELDOUT = [
    dict(name="heldout_chemistry", text=CHEM, expect=dict(
        structure=True, sections={"abstract", "introduction", "methodology", "results", "conclusion"},
        title="Photocatalytic Degradation", authors=["Sana Iqbal", "Pedro Alvarez", "Ming Zhao"], year=2019,
        study_type="experiment", gaps=True, problem=True)),
    dict(name="heldout_acm_systems", text=ACM, expect=dict(
        structure=True, sections={"abstract", "introduction", "methodology", "results", "discussion", "conclusion"},
        title="FastLog", authors=["Tomasz Kowalski", "Hannah Lee"], year=2023, datasets=["TPC-C"], gaps=True, problem=True)),
    dict(name="heldout_psychology_apa", text=PSYCH, expect=dict(
        structure=True, sections={"abstract", "introduction", "methodology", "results", "discussion", "limitations"},
        title="Mindfulness Training Reduces", authors=["Priya Nair", "Olivia Brown"], sample="96",
        study_type="experiment", metrics=["p-value"], gaps=True)),
    dict(name="heldout_business_case", text=BUSINESS, expect=dict(
        structure=True, sections={"abstract", "introduction", "results", "future_work", "conclusion"},
        title="Digital Transformation at a Mid-Sized", authors=["Karan Malhotra"], year=2021,
        study_type="case", gaps=True)),
    dict(name="heldout_french", text=FRENCH, expect=dict(
        structure=True, sections={"abstract", "introduction", "methodology", "results", "discussion", "conclusion"},
        title="Effets de l'Activité", authors=["Camille Dubois", "Julien Moreau"], year=2020,
        sample="540", study_type="survey", problem=True, gaps=True)),
    dict(name="heldout_case_report", text=CASE_REPORT, expect=dict(
        structure=True, sections={"abstract", "introduction", "discussion", "conclusion"},
        title="Spontaneous Regression", authors=["Rahul Menon", "Elisa Ferrari"], year=2022,
        study_type="case", gaps=True)),
    dict(name="heldout_nature_style", text=NATURE, expect=dict(
        structure=True, sections={"introduction", "results", "discussion", "methodology"},
        title="Rapid Adaptation of Soil Microbes", authors=["Elena Rossi", "Kwame Mensah", "David Miller"], gaps=True)),
]
