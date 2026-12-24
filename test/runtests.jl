# Full test suite for ActiveInferenceImplementations.
#
# The mean-field VMP model is declared in `specs/normal_vmp.gnn.md`, so these
# tests read the declarations and compare each RxInfer sweep with an
# independent reference as well as checking the stated recovery properties.
#
# `test/static_tests.jl` holds the gates that do not need RxInfer and runs as
# its own fast arm; this file includes it and adds inference.
#
# Run the documented gate with:
#
#     julia --project=. test/runtests.jl

using Distributions
using Random
using Test

using RxInfer

const NORMAL_NOTEBOOK = joinpath(dirname(@__DIR__), "RxInfer.jl", "01_message_passing.ipynb")

# Allow only the tutorial's computational prefix, with numeric literals or the
# indicated parameter references at these input positions. Check parsed syntax,
# not formatting. An unsupported edit must fail closed, not silently run a copy.
const NORMAL_INPUTS = (
    INPUT_SWEEPS = :(PARAMETERS.vmp_iterations),
    INPUT_SEED = :(PARAMETERS.seed),
    INPUT_DATA_MEAN = :(PARAMETERS.data_mean),
    INPUT_DATA_PRECISION = :(PARAMETERS.data_precision),
    INPUT_COUNT = :(PARAMETERS.n_observations),
    INPUT_MODEL_MEAN = :m_μ,
    INPUT_MODEL_VARIANCE = :m_v,
    INPUT_MODEL_SHAPE = :w_α,
    INPUT_MODEL_RATE = :w_β,
    INPUT_PRIOR_MEAN = :(PARAMETERS.m_prior_mean),
    INPUT_PRIOR_VARIANCE = :(PARAMETERS.m_prior_variance),
    INPUT_PRIOR_SHAPE = :(PARAMETERS.w_prior_shape),
    INPUT_PRIOR_RATE = :(PARAMETERS.w_prior_rate),
    INPUT_ITERATIONS = :vmp_iterations,
)

const NORMAL_CELL_FORMS = map(Meta.parseall, (
    raw"""
    using RxInfer, Distributions, Random
    include(joinpath(@__DIR__, "..", "src", "spec_reader.jl"))
    """,
    raw"""
    const PARAMETERS = spec_parameters()
    const vmp_iterations = INPUT_SWEEPS
    rng = MersenneTwister(INPUT_SEED)
    data = rand(rng, Normal(INPUT_DATA_MEAN, sqrt(inv(INPUT_DATA_PRECISION))), INPUT_COUNT)
    println(spec_summary())
    println()
    println("sample mean:      ", mean(data))
    println("sample precision: ", 1 / var(data))
    """,
    raw"""
    @model function normal_estimation(y, m_μ, m_v, w_α, w_β)
        m ~ NormalMeanVariance(INPUT_MODEL_MEAN, INPUT_MODEL_VARIANCE)
        w ~ Gamma(shape = INPUT_MODEL_SHAPE, rate = INPUT_MODEL_RATE)
        for i in eachindex(y)
            y[i] ~ NormalMeanPrecision(m, w)
        end
    end
    """,
    raw"""
    constraints = MeanField()
    initialization = @initialization(begin
        q(m) = vague(NormalMeanVariance)
        q(w) = vague(GammaShapeRate)
    end)
    nothing
    """,
    raw"""
    result = infer(
        model = normal_estimation(
            m_μ = INPUT_PRIOR_MEAN,
            m_v = INPUT_PRIOR_VARIANCE,
            w_α = INPUT_PRIOR_SHAPE,
            w_β = INPUT_PRIOR_RATE,
        ),
        data = (y = data,),
        constraints = constraints,
        initialization = initialization,
        iterations = INPUT_ITERATIONS,
        free_energy = true,
    )
    m_marginals = result.posteriors[:m]
    w_marginals = result.posteriors[:w]
    """,
))

function normal_notebook_sources()
    # Python is already required for the independent reference. Read only code
    # sources, not stored outputs, and keep the syntax boundaries between cells.
    extract = raw"""
    import json
    import sys
    with open(sys.argv[1], encoding="utf-8") as stream:
        cells = json.load(stream)["cells"]
    sources = ["".join(cell["source"]) for cell in cells if cell["cell_type"] == "code"]
    sources = sources[:int(sys.argv[2])]
    if any("\0" in source for source in sources):
        raise ValueError("NUL in tutorial source")
    sys.stdout.buffer.write("\0".join(sources).encode("utf-8"))
    """
    python = get(ENV, "PYTHON_BIN", "python3")
    return split(read(`$python -c $extract $NORMAL_NOTEBOOK $(length(NORMAL_CELL_FORMS))`, String), '\0')
end

function allowed_normal_form(actual, expected)
    if expected isa Expr
        return actual isa Expr && actual.head === expected.head &&
               length(actual.args) == length(expected.args) &&
               all(allowed_normal_form(a, e) for (a, e) in zip(actual.args, expected.args))
    elseif expected isa LineNumberNode
        return actual isa LineNumberNode
    elseif expected isa Symbol && hasproperty(NORMAL_INPUTS, expected)
        return (actual isa Union{Int, Float64} && isfinite(actual)) ||
               allowed_normal_form(actual, getproperty(NORMAL_INPUTS, expected))
    end
    return isequal(actual, expected)
end

function load_normal_notebook(sources = normal_notebook_sources())
    length(sources) == length(NORMAL_CELL_FORMS) ||
        throw(ArgumentError("incomplete computational prefix in $NORMAL_NOTEBOOK"))
    cells = map(Meta.parseall, sources)
    for (index, (actual, expected)) in enumerate(zip(cells, NORMAL_CELL_FORMS))
        allowed_normal_form(actual, expected) ||
            throw(ArgumentError("unsupported Normal tutorial code in code cell $index of $NORMAL_NOTEBOOK"))
    end

    # Evaluate only the checked forms. Use the already-read trusted spec in
    # place of the include; skip display statements and all subsequent cells.
    imports, sample, model, setup, posterior =
        map(cell -> filter(x -> !(x isa LineNumberNode), cell.args), cells)
    tutorial = Module(gensym(:NormalTutorial))
    Core.eval(tutorial, imports[1])
    Core.eval(tutorial, :(const PARAMETERS = $PARAMETERS))
    for statement in (sample[2:4]..., only(model), setup[1:2]...)
        Core.eval(tutorial, statement)
    end
    # The original call takes the notebook's data. Make that binding a
    # function argument so the missing-observation control uses the same model.
    infer_with_data = Core.eval(tutorial, :(data -> $(posterior[1].args[2])))
    return (; data = Base.invokelatest(getfield, tutorial, :data), infer_with_data)
end

"""Run the tutorial's mean-field VMP inference on the supplied observations."""
function declared_inference(data, tutorial = load_normal_notebook())
    return Base.invokelatest(tutorial.infer_with_data, data)
end

function reference_trajectory(p, data, initial_m)
    center = mean(data)
    scatter = sum(y -> (y - center)^2, data)
    inputs = (
        length(data), p.vmp_iterations, center, scatter,
        p.m_prior_mean, p.m_prior_variance, p.w_prior_shape, p.w_prior_rate,
        mean(initial_m), var(initial_m),
    )
    python = get(ENV, "PYTHON_BIN", "python3")
    script = joinpath(dirname(@__DIR__), "scripts", "normal_vmp_reference.py")
    rows = eachline(IOBuffer(read(`$python $script $inputs`)))
    return [
        NamedTuple{(:mean, :variance, :precision)}(Tuple(parse.(Float64, split(row, ','))))
        for row in rows
    ]
end

function posterior_trajectory(result)
    return [
        (; mean = mean(m), variance = var(m), precision = mean(w))
        for (m, w) in zip(result.posteriors[:m], result.posteriors[:w])
    ]
end

function first_trajectory_mismatch(observed, expected)
    for (step, (actual, target)) in enumerate(zip(observed, expected))
        for field in (:precision, :mean, :variance)
            a, b = getproperty(actual, field), getproperty(target, field)
            # Roundoff across implementations is expected. Do not apply an
            # absolute floor to the tiny first expected precision.
            atol = field === :mean ? 1e-13 : 0.0
            if !isapprox(a, b; rtol = 1e-9, atol)
                return (; step, field, observed = a, expected = b)
            end
        end
    end
    if length(observed) != length(expected)
        return (;
            step = min(length(observed), length(expected)) + 1, field = :iteration_count,
            observed = length(observed), expected = length(expected),
        )
    end
    return nothing
end

@testset "ActiveInferenceImplementations" begin
    # The static gates run as their own arm (`test/static_tests.jl`); here they
    # are part of the same aggregate count.
    include(joinpath(@__DIR__, "static_tests.jl"))

    @testset "mean-field VMP recovers the declared data statistics" begin
        sources = normal_notebook_sources()
        tutorial = load_normal_notebook(sources)
        data = tutorial.data
        declared = declared_data(PARAMETERS)
        @test data == declared
        initial_m = vague(NormalMeanVariance)
        result = declared_inference(data, tutorial)
        m_marginals = result.posteriors[:m]
        w_marginals = result.posteriors[:w]

        @test length(m_marginals) == PARAMETERS.vmp_iterations
        @test length(w_marginals) == PARAMETERS.vmp_iterations
        @test length(result.free_energy) == PARAMETERS.vmp_iterations

        # Sample statistics of the declared data.
        sample_mean = mean(data)
        sample_precision = 1 / var(data)

        # Independent priors couple through the likelihood. These loose
        # tolerances check recovery under a factorized approximation.
        @test isapprox(mean(m_marginals[end]), sample_mean; atol = 0.1)
        @test isapprox(mean(w_marginals[end]), sample_precision; atol = 0.02)

        @testset "mean-field coordinates in recorded order" begin
            p = PARAMETERS
            expected = reference_trajectory(p, declared, initial_m)
            observed = posterior_trajectory(result)
            @test first_trajectory_mismatch(observed, expected) === nothing

            @testset "notebook-only changes diverge from the declared trajectory" begin
                reseeded = copy(sources)
                reseeded[2] = replace(sources[2], r"PARAMETERS\s*\.\s*seed" => string(p.seed + 1))
                alternate = load_normal_notebook(reseeded)
                reseeded_result = declared_inference(alternate.data, alternate)
                @test first_trajectory_mismatch(posterior_trajectory(reseeded_result), expected) !== nothing

                changed_prior = copy(sources)
                changed_prior[3] = replace(sources[3], r"shape\s*=\s*w_α" => "shape = 2.0")
                alternate = load_normal_notebook(changed_prior)
                prior_result = declared_inference(alternate.data, alternate)
                mismatch = first_trajectory_mismatch(posterior_trajectory(prior_result), expected)
                @test mismatch !== nothing && mismatch.step == 1 && mismatch.field === :precision
            end

            shape = p.w_prior_shape + length(data) / 2
            for w in w_marginals
                @test mean(w)^2 / var(w) ≈ shape
            end

            # Drop one observation from the same draw, changing the likelihood
            # count but not the seed, priors, initialization, or iteration count.
            shorter = declared_inference(view(data, 1:(length(data) - 1)), tutorial)
            mismatch = first_trajectory_mismatch(posterior_trajectory(shorter), expected)
            @test mismatch !== nothing && mismatch.step == 1 && mismatch.field === :precision

            # Omit uncertainty in just the second precision message, keeping
            # the other measured coordinates unchanged to isolate the error.
            residual = sum(y -> (y - observed[1].mean)^2, data)
            plugin_precision = shape / (p.w_prior_rate + residual / 2)
            observed[2] = merge(observed[2], (; precision = plugin_precision))
            mismatch = first_trajectory_mismatch(observed, expected)
            @test mismatch !== nothing && mismatch.step == 2 && mismatch.field === :precision
        end

        # The approximation concentrates on the data as the iterations run.
        @test abs(mean(m_marginals[end]) - sample_mean) <
              abs(mean(m_marginals[1]) - sample_mean)
        @test std(m_marginals[end]) < std(m_marginals[1])

        # The free energy is the objective the iterations minimize.
        @test result.free_energy[end] < result.free_energy[1]
    end
end
