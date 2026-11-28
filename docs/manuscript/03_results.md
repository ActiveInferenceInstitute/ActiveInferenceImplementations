# Implementation evidence

Static checks guard model declarations and retired notebook API tokens without running RxInfer. The Julia suite runs an independent parameter-recovery exercise [@tests]. The notebooks themselves execute headlessly in a separate arm, which writes to an execution directory while retaining the committed notebooks. This division allows a course maintainer to tell whether a failure came from authoring conventions, numerical recovery, or the kernel execution surface [@gate].

The teaching sequence supports comparing exact Beta–Bernoulli updating with approximate Normal-model updating. It does not support a claim that the methods solve the same inferential problem or that approximate inference generally recovers all posteriors.
