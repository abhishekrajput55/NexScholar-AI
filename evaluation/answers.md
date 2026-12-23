# Answers to check by hand
For each answer write: correct, partly correct or wrong.

## q1 (1706.03762v7.pdf; expected pages 7)
**Question:** How long did training take?

**Answer:** Depending on the model and training setup:
- For the big models, training took 300,000 steps, which is 3.5 days [1].
- For BERTBASE and BERTLARGE pretraining, each pretraining took 4 days to complete [3].

Found: 1706.03762v7:p7 1810.04805v2:p14 1810.04805v2:p13 1810.04805v2:p16 1810.04805v2:p16

## q2 (1706.03762v7.pdf; expected pages 1 8)
**Question:** What BLEU score did the big Transformer get on English-to-German translation?

**Answer:** The big Transformer model achieved a BLEU score of 28.4 on the English-to-German translation task [1][2].

Found: 1706.03762v7:p8 1706.03762v7:p8 1706.03762v7:p9 1706.03762v7:p8 1810.04805v2:p8

## q3 (1706.03762v7.pdf; expected pages 7)
**Question:** Which optimizer was used for training?

**Answer:** The Adam optimizer was used for training [1].

Found: 1706.03762v7:p7 1810.04805v2:p14 1810.04805v2:p16 1810.04805v2:p3 1810.04805v2:p7

## q4 (1706.03762v7.pdf; expected pages 5 9)
**Question:** How many attention heads does the base model use?

**Answer:** The base model (BERT_BASE) uses 12 self-attention heads [4]. (The Transformer model described in [1] employs 8 parallel attention layers or heads).

Found: 1706.03762v7:p5 1706.03762v7:p14 1706.03762v7:p3 1810.04805v2:p3 1706.03762v7:p13

## q5 (1706.03762v7.pdf; expected pages 3)
**Question:** How many layers does the encoder have?

**Answer:** The encoder is composed of a stack of $N = 6$ identical layers [1].

Found: 1706.03762v7:p3 1706.03762v7:p6 1706.03762v7:p5 1706.03762v7:p5 1706.03762v7:p3

## q6 (1706.03762v7.pdf; expected pages 6 7)
**Question:** Why did the authors prefer self-attention over recurrent layers?

**Answer:** The authors preferred self-attention because:
- It connects all positions with a constant number of sequentially executed operations, whereas a recurrent layer requires $O(n)$ sequential operations [2].
- It provides shorter path lengths between long-range dependencies, making it easier to learn such dependencies [2].

Found: 1706.03762v7:p6 1706.03762v7:p6 1706.03762v7:p2 1706.03762v7:p5 1706.03762v7:p3

## q7 (1706.03762v7.pdf; expected pages 7 8)
**Question:** What regularization methods were used during training?

**Answer:** The uploaded papers do not provide enough evidence to answer this.

Found: 1706.03762v7:p7 1810.04805v2:p16 1810.04805v2:p3 1810.04805v2:p14 1810.04805v2:p16

## q8 (1810.04805v2.pdf; expected pages 1 4)
**Question:** What are the two pre-training tasks of BERT?

**Answer:** The two pre-training tasks of BERT are the "masked LM" (MLM) and the "next sentence prediction" (NSP) task [4][5].

Found: 1810.04805v2:p14 1810.04805v2:p3 1810.04805v2:p3 1810.04805v2:p8 1810.04805v2:p13

## q9 (1810.04805v2.pdf; expected pages 4)
**Question:** What percentage of tokens is masked in the masked language model?

**Answer:** In the masked language model, 15% of all WordPiece tokens (or token positions) are masked or chosen for prediction in each sequence [1][3].

Found: 1810.04805v2:p4 1810.04805v2:p12 1810.04805v2:p13 1810.04805v2:p4 1810.04805v2:p16

## q10 (1810.04805v2.pdf; expected pages 5 14)
**Question:** What data was BERT pre-trained on?

**Answer:** BERT was pre-trained on the BooksCorpus (800M words) and Wikipedia (2,500M words) [1].

Found: 1810.04805v2:p14 1810.04805v2:p3 1810.04805v2:p16 1810.04805v2:p3 1810.04805v2:p13

## q11 (1810.04805v2.pdf; expected pages 3)
**Question:** How many parameters does BERT large have?

**Answer:** BERT large has 340 million (340M) parameters [1][2].

Found: 1810.04805v2:p8 1810.04805v2:p3 1810.04805v2:p14 1810.04805v2:p9 1810.04805v2:p7

## q12 (1810.04805v2.pdf; expected pages 1 6)
**Question:** What GLUE score did BERT large reach?

**Answer:** On the official GLUE leaderboard, BERT LARGE obtains a score of 80.5 [3].

Found: 1810.04805v2:p6 1810.04805v2:p7 1810.04805v2:p6 1810.04805v2:p8 1810.04805v2:p6

## q13 (no paper; out of scope, should refuse)
**Question:** What is the capital of France?

**Answer:** The uploaded papers do not provide enough evidence to answer this.

Found: 1706.03762v7:p8 1706.03762v7:p7 1706.03762v7:p3 1706.03762v7:p6 1706.03762v7:p3

## q14 (no paper; out of scope, should refuse)
**Question:** Who won the 2018 FIFA World Cup?

**Answer:** The uploaded papers do not provide enough evidence to answer this.

Found: 1810.04805v2:p6 1810.04805v2:p7 1810.04805v2:p7 1810.04805v2:p4 1810.04805v2:p16

## q15 (no paper; out of scope, should refuse)
**Question:** What accuracy did the paper report on the ImageNet image classification benchmark?

**Answer:** The uploaded papers do not provide enough evidence to answer this.

Found: 1810.04805v2:p3 1810.04805v2:p14 1810.04805v2:p8 1810.04805v2:p6 1706.03762v7:p12
