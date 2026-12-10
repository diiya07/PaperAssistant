SAMPLE = """Deep Learning for Early Plant Disease Detection from Leaf Images
Anita Sharma, Rahul Verma and Priya Nair
Department of Computer Science, Example University, India
Published 2023

Abstract
Plant diseases cause major crop losses, and early detection is essential for food security. In this paper we
propose a convolutional neural network (CNN) pipeline that classifies leaf images into healthy and diseased categories.
We trained and evaluated our models on the PlantVillage dataset using ResNet-50 and a lightweight CNN baseline.
Our approach achieves an accuracy of 96.4% and outperforms the baseline by a significant margin.
Keywords: plant disease, deep learning, image classification

1. Introduction
Agriculture feeds billions of people, yet pests and diseases destroy a large share of harvests every year.
Farmers in rural regions often lack access to trained experts who can diagnose a sick plant quickly.
Manual inspection is slow, subjective and expensive when fields are large.
Recent advances in computer vision make automatic diagnosis from smartphone photos realistic.
This paper addresses the problem of recognising common leaf diseases with limited computing resources.
We make three contributions: a clean training pipeline, a careful comparison of architectures, and an error analysis.
The remainder of the paper describes related work, our method, the experiments and our conclusions.

2. Related Work
Early systems relied on hand-crafted colour and texture features combined with SVM classifiers.
Deep convolutional networks later replaced manual feature design and improved accuracy considerably.
Transfer learning from ImageNet became the standard way to train models on small agricultural datasets.

3. Methodology
3.1 Dataset
We used the PlantVillage dataset, which contains more than fifty thousand labelled leaf images across many crops.
Images were resized to 224 by 224 pixels and normalised using the channel statistics of ImageNet.
The data was split into training, validation and test sets using a ratio of 70, 15 and 15 percent.
3.2 Model
Our main model is a ResNet-50 network pre-trained on ImageNet and fine-tuned on the leaf images.
We replace the final layer with a classifier that predicts the disease class of each image.
We also train a small CNN from scratch to serve as a baseline for comparison.
Training uses the Adam optimiser, a learning rate of 0.001 and data augmentation with flips and rotations.

4. Results
The fine-tuned ResNet-50 reaches an accuracy of 96.4% on the held-out test set.
The baseline CNN reaches an accuracy of 91.2%, so transfer learning clearly improves performance.
The F1 score of the main model is 0.95, and precision and recall are both above 94%.
Most errors occur between visually similar diseases of the same crop, such as early and late blight.
Training the ResNet-50 model takes about forty minutes on a single consumer graphics card.

5. Discussion
The results confirm that pre-trained features transfer well to leaf images even with modest data.
Augmentation reduced overfitting and increased validation accuracy during training.

6. Limitations
Our study is limited to images captured under controlled laboratory conditions with plain backgrounds.
The model did not see photos taken in real fields, so performance there may be considerably lower.
We only evaluated a single dataset, which restricts how far the conclusions generalise.

7. Conclusion and Future Work
We presented a deep learning pipeline that detects plant diseases with an accuracy of 96.4%.
The approach is simple, fast to train and suitable for deployment on modest hardware.
In future work we plan to collect field images and to test lightweight models on mobile phones.
Further research should explore explainability methods so that farmers can trust the predictions.

Acknowledgements
The authors thank the university for providing computing resources.

References
[1] K. He, X. Zhang, S. Ren and J. Sun. Deep residual learning for image recognition. CVPR, 2016.
[2] D. Hughes and M. Salathe. An open access repository of images on plant health. arXiv, 2015.
"""
