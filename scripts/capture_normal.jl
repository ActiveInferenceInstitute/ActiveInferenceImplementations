# Explicitly refresh the synthetic sample and RxInfer trajectory for the paper.
# Load the same model as the full suite. A failed recovery check stops export.
include(joinpath(@__DIR__, "..", "test", "runtests.jl"))
using SHA

function capture_normal()
    data = declared_data(PARAMETERS)
    result = declared_inference(data)
    dir = joinpath(@__DIR__, "..", "docs", "manuscript", "figures")
    mkpath(dir)
    open(joinpath(dir, "sample.csv"), "w") do io
        println(io, "observation")
        foreach(y -> println(io, y), data)
    end
    open(joinpath(dir, "iterations.csv"), "w") do io
        println(io, "iteration,mean,variance,precision,free_energy")
        for (k, (m, w, f)) in enumerate(zip(
            result.posteriors[:m], result.posteriors[:w], result.free_energy,
        ))
            println(io, join((k, mean(m), var(m), mean(w), f), ","))
        end
    end
    open(joinpath(dir, "source.txt"), "w") do io
        println(io, "Julia ", VERSION)
        println(io, "RxInfer ", pkgversion(RxInfer))
        println(io, "Distributions ", pkgversion(Distributions))
        println(io, "GNN SHA256 ", bytes2hex(sha256(read(SPEC_PATH))))
    end
end

capture_normal()
