# Methods

For $n$ independent Bernoulli observations with $s$ successes and a $\mathrm{Beta}(a,b)$ prior, the posterior is $\mathrm{Beta}(a+s,b+n-s)$. The coin lesson constructs the posterior and scales the dataset, making the contribution of each message visible [@coin]. Its canonical GNN coin model is maintained in ActInf_RxInfer.

The Normal-model lesson factors the joint posterior over mean and precision and iterates message updates. Its input priors, observation settings, seed, and iteration count come through the local GNN declaration and Julia reader [@gnn; @vmp]. This keeps the experiment inputs inspectable alongside the worksheet.
