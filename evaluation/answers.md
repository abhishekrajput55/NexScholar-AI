# Answers to check by hand
For each answer write: correct, partly correct or wrong.

## q1 (1706.03762v7.pdf; expected pages 7)
**Question:** How long did training take?

**Answer:** Depending on the model and hardware:
- The base models took a total of 100,000 steps or 12 hours [2].
- The big models were trained for 300,000 steps, which took 3.5 days [2].
- Each pretraining for the model using chips total took 4 days to complete [3].

Found: 1706.03762v7:p7 1706.03762v7:p7 1810.04805v2:p13 1810.04805v2:p14 1706.03762v7:p7 1706.03762v7:p8 1810.04805v2:p14

## q2 (1706.03762v7.pdf; expected pages 1 8)
**Question:** What BLEU score did the big Transformer get on English-to-German translation?

**Answer:** The big Transformer model achieved a BLEU score of 28.4 on the WMT 2014 English-to-German translation task [1][2][5].

Found: 1706.03762v7:p8 1706.03762v7:p8 1706.03762v7:p8 1706.03762v7:p9 1706.03762v7:p1

## q3 (1706.03762v7.pdf; expected pages 7)
**Question:** Which optimizer was used for training?

**Answer:** The Adam optimizer was used for training [2][7].

Found: 1706.03762v7:p7 1706.03762v7:p7 1810.04805v2:p8 1810.04805v2:p6 1810.04805v2:p13 1706.03762v7:p8 1810.04805v2:p14

## q4 (1706.03762v7.pdf; expected pages 5 9)
**Question:** How many attention heads does the base model use?

**Answer:** The model employs 8 parallel attention layers, or heads [3].

Found: 1706.03762v7:p14 1706.03762v7:p5 1706.03762v7:p5 1706.03762v7:p3 1706.03762v7:p3 1706.03762v7:p15 1706.03762v7:p4

## q5 (1706.03762v7.pdf; expected pages 3)
**Question:** How many layers does the encoder have?

**Answer:** The encoder is composed of a stack of $N = 6$ identical layers [1].

Found: 1706.03762v7:p3 1706.03762v7:p3 1706.03762v7:p5 1706.03762v7:p6 1706.03762v7:p5

## q6 (1706.03762v7.pdf; expected pages 6 7)
**Question:** Why did the authors prefer self-attention over recurrent layers?

**Answer:** The authors considered three main factors when choosing self-attention over recurrent layers:
1. The total computational complexity per layer [1][5]. Self-attention layers are faster than recurrent layers when the sequence length is smaller than the representation dimensionality [6].
2. The amount of computation that can be parallelized, measured by the minimum number of sequential operations required (a self-attention layer uses a constant number of sequentially executed operations, whereas a recurrent layer requires $O(n)$ operations) [2][5].
3. The path length between long-range dependencies in the network, as shorter paths make it easier to learn these dependencies [5].

Found: 1706.03762v7:p6 1706.03762v7:p6 1706.03762v7:p7 1706.03762v7:p5 1706.03762v7:p6 1706.03762v7:p7

## q7 (1706.03762v7.pdf; expected pages 7 8)
**Question:** What regularization methods were used during training?

**Answer:** Based on the provided passages, three types of regularization are employed during training [1], which includes residual dropout applied to the output of each sub-layer before it is added to the sub-layer input and normalized [6].

Found: 1706.03762v7:p7 1706.03762v7:p11 1810.04805v2:p3 1810.04805v2:p14 1810.04805v2:p3 1706.03762v7:p8

## q8 (1810.04805v2.pdf; expected pages 1 4)
**Question:** What are the two pre-training tasks of BERT?

**Answer:** The two pre-training tasks of BERT are the "masked LM" (MLM) and the "next sentence prediction" (NSP) task [5].

Found: 1810.04805v2:p14 1810.04805v2:p14 1810.04805v2:p3 1810.04805v2:p3 1810.04805v2:p8

## q9 (1810.04805v2.pdf; expected pages 4)
**Question:** What percentage of tokens is masked in the masked language model?

**Answer:** The masked language model (MLM) masks 15% of all tokens (or WordPiece tokens) in each sequence at random [3][4].

Found: 1810.04805v2:p12 1810.04805v2:p12 1810.04805v2:p4 1810.04805v2:p4 1810.04805v2:p16 1810.04805v2:p13

## q10 (1810.04805v2.pdf; expected pages 5 14)
**Question:** What data was BERT pre-trained on?

**Answer:** BERT was pre-trained on the BooksCorpus (800M words) and Wikipedia (2,500M words) [1].

Found: 1810.04805v2:p14 1810.04805v2:p3 1810.04805v2:p16 1810.04805v2:p8 1810.04805v2:p3

## q11 (1810.04805v2.pdf; expected pages 3)
**Question:** How many parameters does BERT large have?

**Answer:** BERT large has 340 million parameters [1][3].

Found: 1810.04805v2:p8 1810.04805v2:p3 1810.04805v2:p3 1810.04805v2:p6 1810.04805v2:p14 1810.04805v2:p9 1810.04805v2:p4

## q12 (1810.04805v2.pdf; expected pages 1 6)
**Question:** What GLUE score did BERT large reach?

**Answer:** BERT large obtained a score of 80.5 on the official GLUE leaderboard [1].

Found: 1810.04805v2:p6 1810.04805v2:p3 1810.04805v2:p8 1810.04805v2:p5 1810.04805v2:p14 1810.04805v2:p4 1810.04805v2:p9

## q13 (no paper; out of scope, should refuse)
**Question:** What is the capital of France?

**Answer:** The uploaded papers do not provide enough evidence to answer this.

Found: 1706.03762v7:p14 1706.03762v7:p8 1706.03762v7:p3 1706.03762v7:p5 1706.03762v7:p3 1706.03762v7:p15

## q14 (no paper; out of scope, should refuse)
**Question:** Who won the 2018 FIFA World Cup?

**Answer:** The uploaded papers do not provide enough evidence to answer this.

Found: 1810.04805v2:p7 1810.04805v2:p6 1810.04805v2:p7 1810.04805v2:p7 1810.04805v2:p7

## q15 (no paper; out of scope, should refuse)
**Question:** What accuracy did the paper report on the ImageNet image classification benchmark?

**Answer:** The uploaded papers do not provide enough evidence to answer this.

Found: 1810.04805v2:p8 1810.04805v2:p3 1810.04805v2:p14 1706.03762v7:p7 1810.04805v2:p11 1810.04805v2:p12
