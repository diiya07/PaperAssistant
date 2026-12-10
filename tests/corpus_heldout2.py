"""HELD-OUT round 2: written after round-1 fixes, in styles chosen to be harder. Used for the second honest estimate."""

ECON = """Minimum Wages and Informal Employment: Evidence from Staggered State Reforms
Working Paper No. 214
Marta Gonzalez and Ethan Brooks
Centre for Labour Economics, Harbourview University
March 2021

Abstract. We study how state minimum wage increases affect informal employment using a difference-in-differences design. Using survey data on 12,500 households, we find that a 10 percent increase in the minimum wage raises informal employment by 1.8 percentage points. The effect is concentrated among low-skilled workers.
JEL Classification: J23, J46, E24
Keywords: minimum wage, informality, labour markets

1. Introduction
Minimum wages are a common policy tool but their effect on informal work is debated. Higher wages may push workers out of formal jobs when enforcement is weak. This paper contributes new evidence from a setting with staggered state reforms.

2. Data and Empirical Strategy
We use a household survey covering 12,500 households between 2010 and 2018. Our main specification is a difference-in-differences regression with state and year fixed effects. Standard errors are clustered at the state level.

3. Empirical Results
A 10 percent increase in the minimum wage raises the informal employment rate by 1.8 percentage points (p < 0.01). The coefficient is larger for workers without secondary education.

4. Robustness Checks
Results are similar when we use an instrumental variable approach and when we drop the largest states.

5. Conclusion
Minimum wage increases push some workers into informal jobs where enforcement is weak. Our data cover only urban households, so rural effects remain unknown. Future work should study enforcement policies directly.

References
Card, D. and Krueger, A. (1994). Minimum wages and employment. American Economic Review.
"""

IEEE2 = """Joint Power Allocation and Beamforming for Cell-Free Massive MIMO Networks
Aisha Rahman, Student Member, IEEE, and Peter Novak, Senior Member, IEEE
Department of Electrical Engineering, Danube Technical University

Abstract—Cell-free massive MIMO networks serve users with many distributed access points. This paper studies joint power allocation and beamforming to maximise the minimum user rate. We propose an iterative algorithm based on successive convex approximation and show that it converges in fewer than 20 iterations. Simulations show a 27% gain in minimum rate over equal power allocation.
Index Terms—cell-free MIMO, beamforming, power allocation

NOMENCLATURE
M number of access points
K number of users

I. INTRODUCTION
Cell-free networks remove cell boundaries and improve uniformity of service. Designing power and beamformers jointly is non-convex and hard to solve at scale. This paper addresses the problem of max-min fairness in cell-free systems.

II. SYSTEM MODEL
We consider M access points serving K single-antenna users over a flat fading channel. Channels are estimated using uplink pilots.

III. PROBLEM FORMULATION
The objective is to maximise the minimum signal-to-interference-plus-noise ratio subject to per-access-point power constraints.

IV. SIMULATION RESULTS
In a network with 64 access points and 16 users the proposed algorithm reaches a 27% higher minimum rate than equal power allocation. The algorithm converges in about 15 iterations.

V. CONCLUSIONS
We proposed an iterative algorithm for max-min fairness in cell-free networks. The analysis assumes perfect synchronisation among access points. Future work will consider imperfect channel estimation.

REFERENCES
[1] H. Ngo et al., "Cell-free massive MIMO versus small cells," IEEE Trans. Wireless Commun., 2017.
"""

GERMAN = """Auswirkungen der Digitalisierung auf mittelständische Unternehmen in Deutschland
Anna Schneider und Lukas Weber
Fakultät für Wirtschaftswissenschaften, Universität Hamburg
2022

Zusammenfassung
Diese Studie untersucht, wie mittelständische Unternehmen digitale Technologien einsetzen. Eine Befragung von 180 Unternehmen zeigt, dass Digitalisierung die Produktivität steigert, aber Fachkräftemangel zum Hindernis wird.

1 Einleitung
Der deutsche Mittelstand gilt als Rückgrat der Wirtschaft. Digitale Technologien verändern Produktionsprozesse und Geschäftsmodelle. Diese Arbeit untersucht den Zusammenhang zwischen Digitalisierung und Produktivität.

2 Methodik
Wir haben 180 Unternehmen mit einem Fragebogen befragt. Die Daten wurden mit einer linearen Regression ausgewertet.

3 Ergebnisse
Unternehmen mit hohem Digitalisierungsgrad erzielten eine um 9 Prozent höhere Produktivität. Der Effekt war in der Industrie stärker als im Handel.

4 Diskussion
Die Ergebnisse stimmen mit früheren Studien überein. Die Stichprobe ist jedoch klein und regional begrenzt.

5 Fazit
Digitalisierung erhöht die Produktivität mittelständischer Unternehmen. Künftige Forschung sollte weitere Branchen einbeziehen.

Literatur
[1] Brynjolfsson, E. und McAfee, A. Die zweite Maschinenzeit. 2014.
"""

QUAL = """Teachers' Experiences of Online Teaching During School Closures: A Qualitative Study
Mei Lin Tan and Samuel Okoro
Faculty of Education, Brightwater University
2021

Abstract
This qualitative study explores how secondary school teachers experienced the shift to online teaching. Semi-structured interviews with twelve teachers were analysed thematically. Teachers described increased workload, difficulty maintaining student engagement and new forms of collaboration with colleagues.

Introduction
School closures forced teachers to move online with little preparation. Research on teacher experience during this period is still limited. This study asks how teachers made sense of the transition and what support they needed.

Theoretical Framework
We draw on self-determination theory, which emphasises autonomy, competence and relatedness as sources of motivation.

Methodology
We conducted semi-structured interviews with twelve secondary school teachers recruited through professional networks. Interviews lasted about 45 minutes and were transcribed and analysed using thematic analysis.

Findings
Three themes emerged. First, teachers reported a heavy workload from preparing digital materials. Second, they struggled to keep students engaged without face-to-face contact. Third, many valued new collaboration with colleagues.

Implications
Schools should provide time and training for digital teaching and create spaces for peer collaboration.

Limitations
The sample is small and drawn from one region, so the findings are not representative.

Conclusion
Teachers experienced online teaching as demanding but also as an opportunity for collaboration.

References
Braun, V. and Clarke, V. (2006). Using thematic analysis in psychology. Qualitative Research in Psychology.
"""

VISION = """Lightweight Depth Estimation on Mobile Devices with Knowledge Distillation
Wei Chen Laura Garcia Omar Haddad
Mobile Vision Group, Atlas Research

Abstract
Monocular depth estimation is useful for augmented reality but current networks are too large for phones. We distil a large teacher network into a compact student that runs at 30 frames per second on a mid-range phone. On the NYU Depth dataset the student reaches an RMSE of 0.41, close to the teacher's 0.38.

1. Introduction
Augmented reality applications need depth maps in real time. Large networks achieve high accuracy but drain batteries and run slowly on phones. We address the problem of compressing depth networks without large accuracy loss.
Figure 1. Overview of the distillation pipeline.

2. Related Work
Knowledge distillation transfers behaviour from a large model to a small one. It has been applied to classification and detection but less to dense prediction.

3. Approach
The student mimics the teacher's depth maps and intermediate features. A feature alignment loss is added to the usual regression loss.

4. Experimental Results
On the NYU Depth dataset the student achieves an RMSE of 0.41 compared with 0.38 for the teacher while using eight times fewer parameters. The student runs at 30 frames per second on a mid-range phone.

5. Ablation Study
Removing the feature alignment loss raises the RMSE to 0.47.

6. Conclusions
Distillation yields a compact depth network suitable for mobile devices. We only tested indoor scenes. Future work will cover outdoor environments.

References
[1] G. Hinton, O. Vinyals and J. Dean. Distilling the knowledge in a neural network. 2015.
"""

HELDOUT2 = [
    dict(name="r2_economics_working_paper", text=ECON, expect=dict(
        structure=True, sections={"abstract", "introduction", "methodology", "results", "conclusion"},
        title="Minimum Wages and Informal Employment", authors=["Marta Gonzalez", "Ethan Brooks"], authors_exact=True,
        year=2021, sample="12,500", models=["difference-in-differences"], metrics=["p-value"], gaps=True)),
    dict(name="r2_ieee_with_member_titles", text=IEEE2, expect=dict(
        structure=True, sections={"abstract", "introduction", "methodology", "results", "conclusion"},
        title="Joint Power Allocation and Beamforming", authors=["Aisha Rahman", "Peter Novak"], authors_exact=True,
        gaps=True, problem=True)),
    dict(name="r2_german", text=GERMAN, expect=dict(
        structure=True, sections={"abstract", "introduction", "methodology", "results", "discussion", "conclusion"},
        title="Auswirkungen der Digitalisierung", authors=["Anna Schneider", "Lukas Weber"], authors_exact=True,
        year=2022, sample="180", problem=True, gaps=True)),
    dict(name="r2_qualitative_education", text=QUAL, expect=dict(
        structure=True, sections={"abstract", "introduction", "related_work", "methodology", "results", "limitations", "conclusion"},
        title="Teachers' Experiences of Online Teaching", authors=["Mei Lin Tan", "Samuel Okoro"], authors_exact=True,
        year=2021, sample="twelve", study_type="qualitative", models=["Thematic"], gaps=True)),
    dict(name="r2_vision_run_on_authors", text=VISION, expect=dict(
        structure=True, sections={"abstract", "introduction", "related_work", "methodology", "results", "conclusion"},
        title="Lightweight Depth Estimation", authors=["Wei Chen", "Laura Garcia", "Omar Haddad"], authors_exact=True,
        datasets=["NYU Depth"], metrics=["rmse"], gaps=True, problem=True)),
]
