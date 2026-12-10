"""Keyword phrases of up to three words."""
import sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from core.insights import keywords

SENTS = ["We train a convolutional neural network on leaf images.",
         "The convolutional neural network outperforms the baseline.",
         "A convolutional neural network, transfer learning and data augmentation help.",
         "Transfer learning, data augmentation improve accuracy.",
         "Data augmentation helps; transfer learning too."]


def test_three_word_and_two_word_phrases_are_found():
    got = dict(keywords(SENTS))
    assert got.get("convolutional neural network") == 3
    assert got.get("transfer learning") == 3 and got.get("data augmentation") == 3


def test_a_bigram_inside_a_chosen_trigram_is_dropped():
    got = dict(keywords(SENTS))
    assert "convolutional neural" not in got and "neural network" not in got


def test_a_frequent_bigram_survives_when_it_also_occurs_outside_the_trigram():
    sents = (["A convolutional neural network works.", "A convolutional neural network scales."] +
             [f"{w} neural network {x} helps." for w, x in (("Residual", "pruning"), ("Recurrent", "tuning"), ("Graph", "design"),
                                                          ("Spiking", "coding"), ("Bayesian", "priors"), ("Siamese", "twins"))])
    got = dict(keywords(sents))
    assert got.get("convolutional neural network") == 2 and got.get("neural network") == 8


def test_phrases_never_cross_commas_numbers_or_stopwords():
    sents = ["Images, labels and features matter.", "Images, labels and features matter."]
    got = dict(keywords(sents))
    assert "images labels" not in got and "labels features" not in got
    nums = dict(keywords(["layer 5 features help.", "layer 7 features help."] * 2))
    assert "layer features" not in nums
    assert all(not (k.split()[0] in {"the", "and", "with"} or k.split()[-1] in {"the", "and", "with"}) for k in dict(keywords(SENTS)))


def test_single_words_still_fill_the_list_and_generic_words_are_skipped():
    kws = dict(keywords(["The proposed method improved accuracy.", "Accuracy rose steadily.", "Higher accuracy appeared."]))
    assert kws.get("accuracy") == 3 and "proposed" not in kws and "method" not in kws


def test_empty_short_and_hostile_input():
    assert keywords([]) == [] and keywords(["a"]) == [] and keywords([""] * 5) == []
    t = time.time()
    keywords(["word " * 5000, "abc-" * 3000, "x" * 100000, "alpha beta gamma delta " * 20000])
    assert time.time() - t < 5
