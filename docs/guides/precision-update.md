# Reconstruct a precision message

After running the [Normal worksheet](../../RxInfer.jl/01_message_passing.ipynb), inspect its first fitted mean distribution. The second precision message uses that distribution. Replacing it with its center will change the answer. Predict the direction before running this cell in a scratch copy.

```julia
n = length(data)
incoming = m_marginals[1]
residual = sum(y -> (y - mean(incoming))^2, data)
shape = PARAMETERS.w_prior_shape + n / 2
plugin_rate = PARAMETERS.w_prior_rate + residual / 2
uncertainty = n * var(incoming) / 2
updated = shape / (plugin_rate + uncertainty)
@assert updated ≈ mean(w_marginals[2])
(; plugin=shape / plugin_rate, updated, relative_excess=uncertainty / plugin_rate)
```

For the recorded draw, dropping the positive term raises expected precision from 0.028217 to 0.039279. The Gamma prior uses **rate**. A higher rate at fixed shape lowers the expectation. Evaluate the same expression with the ninth incoming distribution and compare with step ten.

The [derivation](../manuscript/02_methods.md) shows how to integrate the precision out of this model. Compare its [numerical reference](../manuscript/03_results.md) with the fitted variance of the mean. Why can two mean estimates agree closely while one distribution is narrower? The [rendering and evidence guide](../manuscript/README.md) links the full tables and the checks that reproduce this comparison.
