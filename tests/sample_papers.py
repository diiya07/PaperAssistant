PAPER_B = """Transformer-Based Sentiment Classification of Movie Reviews
Meera Iyer and Karan Patel
Department of Information Technology, Example Institute, India
Published 2022

Abstract
Understanding opinions in online reviews is important for recommendation systems and market research. In this paper
we propose a sentiment classifier based on a pre-trained BERT encoder fine-tuned on movie reviews. We evaluated the
model on the IMDb dataset and compared it with an LSTM baseline. Our approach achieves an accuracy of 93.1% and
outperforms the recurrent baseline by a clear margin.
Keywords: sentiment analysis, transformers, text classification

1. Introduction
Millions of people write reviews about films every day, and companies want to understand these opinions automatically.
Traditional bag-of-words methods ignore word order and struggle with sarcasm and negation.
This paper addresses the problem of classifying the sentiment of long reviews with limited labelled data.
Pre-trained language models have changed natural language processing by providing rich contextual representations.
We describe our method, report experiments and discuss limitations.

2. Methodology
2.1 Dataset
We used the IMDb dataset, which contains fifty thousand reviews labelled as positive or negative.
Reviews were tokenised with the WordPiece vocabulary and truncated to 256 tokens.
The data was split into training, validation and test portions of equal size across both classes.
2.2 Model
Our main model is a BERT encoder with a classification head trained for three epochs.
We also train a bidirectional LSTM from scratch as a baseline for comparison.
Training uses the AdamW optimiser with a learning rate of 0.00002 and a batch size of 32.

3. Results
The fine-tuned BERT model reaches an accuracy of 93.1% on the test set.
The LSTM baseline reaches an accuracy of 87.5%, which shows the benefit of pre-training.
The F1 score of the BERT model is 0.93, and recall is slightly higher than precision.
Most errors come from reviews that mix positive and negative statements about different aspects.

4. Limitations
Our study is limited to English reviews, so the results may not transfer to other languages.
We only evaluated a single dataset of movie reviews, which restricts how far the conclusions generalise.

5. Conclusion and Future Work
We presented a BERT-based classifier that reaches an accuracy of 93.1% on movie reviews.
In future work we plan to test multilingual models and to study sarcasm detection in more detail.

References
[1] J. Devlin, M. Chang, K. Lee and K. Toutanova. BERT: pre-training of deep bidirectional transformers. NAACL, 2019.
"""

PAPER_C = """Comparing VGG-16 and Lightweight Networks for Crop Disease Recognition
Sunil Rao and Neha Gupta
School of Engineering, Sample University, India
Published 2024

Abstract
Reliable recognition of crop diseases from leaf photographs can help farmers act before damage spreads. In this paper
we propose a comparison of a VGG-16 network and a lightweight CNN for classifying diseased leaves. We evaluated both
models on the PlantVillage dataset and measured accuracy and recall. Our approach achieves an accuracy of 94.2% with
the VGG-16 model, which outperforms the lightweight CNN on the same test images.

1. Introduction
Crop diseases reduce yields and threaten the income of small farmers in many regions of the world.
Automatic recognition from images could provide cheap advice to farmers who cannot reach an expert quickly.
This paper addresses the problem of choosing a suitable network for leaf disease recognition on modest hardware.
Convolutional networks have become the standard tool for image classification in agriculture.
We describe the data, the models, the experiments and the main conclusions in the following sections.

2. Methodology
2.1 Dataset
We used the PlantVillage dataset with labelled images of healthy and diseased leaves from several crops.
Images were resized to 224 by 224 pixels and augmented with random flips and small rotations.
The images were divided into training, validation and test sets with a ratio of 80, 10 and 10 percent.
2.2 Models
Our main model is a VGG-16 network pre-trained on ImageNet and fine-tuned on the leaf images.
We also train a lightweight CNN with four convolutional layers as a baseline for comparison.
Both networks use the Adam optimiser and a learning rate of 0.0001 for thirty epochs.

3. Results
The fine-tuned VGG-16 model reaches an accuracy of 94.2% on the test set.
The lightweight CNN reaches an accuracy of 89.8%, but it needs far less memory and time.
The recall of the VGG-16 model is 0.93, and errors are concentrated in a few similar looking diseases.

4. Limitations
The images in this dataset were captured in controlled conditions, so field performance may be lower.
We did not measure inference speed on mobile devices, which restricts the practical conclusions.

5. Conclusion and Future Work
We compared two networks and found that VGG-16 gives the best accuracy at higher computational cost.
Further research should test the models on photographs captured directly in farmers' fields.

References
[1] K. Simonyan and A. Zisserman. Very deep convolutional networks for large-scale image recognition. ICLR, 2015.
"""
