# Introduction

A coin offers a useful first check on inference by messages. Given $s$ heads in $n$ independent trials with a $\mathrm{Beta}(a,b)$ prior, multiplying the individual likelihoods produces $\mathrm{Beta}(a+s,b+n-s)$ [@coin]. Both counts enter directly. What replaces a count when each observation depends on two unknown quantities?

In the second lesson each observation informs both a mean and a precision [@vmp]. Estimating the precision requires an expected squared residual. Computing the residual only at the estimated mean removes a contribution that can be large early in inference. The opening graphics trace this effect from the generative model through a recorded run.
