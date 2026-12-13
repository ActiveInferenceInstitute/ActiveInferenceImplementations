# What the messages retain

The sample mean was $-4.325603$ and the reciprocal of the sample variance, with denominator $n-1$, was $0.150017$. We used the Julia recovery model [@tests] with vague initial factors. For stored steps $k=2,\ldots,10$, the precision update uses the preceding mean factor. Each stored mean update uses the current expected precision. The initialization precedes the first stored pair.

At step 1, $v$ was approximately 10. This gave $nv/2=500.00$ to displayed precision. Adding it to $B(\mu)=1275.50$ brought the next expected precision from the hypothetical $0.039279$ to the measured $0.028217$. By step 10 the fitted variance of the mean was much smaller. The recorded free energy fell from 1479.167 to 244.412 between endpoints. Late changes approach floating-point resolution.

| Quantity | Step 10 | Numerical reference |
|:--|--:|--:|
| Mean of $m$ | $-4.296155$ | $-4.295557$ |
| Variance of $m$ | $0.06807830$ | $0.06947823$ |
| Mean of $w$ | $0.14588969$ | $0.14588952$ |

The variance shortfall relative to the reference is 2.015%. Including uncertainty in each message still leaves the independence restriction on the two fitted factors. Close agreement in the means alone gives little information about that restriction.
