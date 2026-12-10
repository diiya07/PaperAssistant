

def test_summary_covers_key_sections_and_skips_layout_sentences():
    from core.summarizer import Sentence, rank_sentences, select
    filler = " ".join(["word"] * 3)
    secs = {"abstract": "We propose a new method for detecting plant disease from leaf photographs today",
            "methodology": "The network was trained on fifty thousand labelled leaf photographs with augmentation applied",
            "results": "The proposed network reached an accuracy of 96.4% on the held out test photographs",
            "conclusion": "Transfer learning therefore makes accurate disease detection practical for small farms"}
    sents = [Sentence(t, s) for s, t in secs.items()]
    sents += [Sentence(f"The rest of this paper is organised as follows in section {i} of the document {filler}", "introduction")
              for i in range(3)]
    out = select(rank_sentences(sents), 80)
    assert all(t in out for t in secs.values()) and "rest of this paper" not in out
