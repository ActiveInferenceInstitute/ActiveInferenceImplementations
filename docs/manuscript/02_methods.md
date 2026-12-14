# Methods

## Independent priors and conditional observations

Write $\mathcal N(\mu,v)$ with variance $v$ and $\mathrm{Gamma}(a,b)$ with shape $a$ and rate $b$. The model declares independent priors $m\sim\mathcal N(m_0,v_0)$ and $w\sim\mathrm{Gamma}(a,b)$ with $(m_0,v_0,a,b)=(0,10,0.1,10)$. The observations are conditionally independent $y_i\mid m,w\sim\mathcal N(m,1/w)$ [@gnn]. The prior variance of $m$ stays fixed as $w$ varies. For this exercise, the generator uses mean $-4$ and precision $0.2$, drawing $n=100$ observations with Julia's Mersenne Twister seeded at 1234.

## Coordinate updates

Set $q(m,w)=q(m)q(w)$ with $q(m)=\mathcal N(\mu,v)$ and write $\tau=E_q[w]$. For each coordinate, exponentiate the expected log joint with respect to the other factor and normalize. Completing the square in $m$ gives

$$
v=\frac{1}{1/v_0+n\tau},\qquad
\mu=v(m_0/v_0+n\tau\bar y).
$$ {#eq:normal-coordinate-update}

For the precision, expand $y_i-m=(y_i-\mu)+(\mu-m)$. The cross term averages to zero, leaving $E_q[(y_i-m)^2]=(y_i-\mu)^2+v$. Let $S=\sum_i(y_i-\bar y)^2$. Collecting the coefficients of $\log w$ and $-w$ gives a Gamma factor with

$$
\alpha=a+n/2,\qquad
\beta=B(\mu)+nv/2,\qquad
B(x)=b+\tfrac12[S+n(x-\bar y)^2].
$$ {#eq:gamma-precision-update}

Holding the incoming mean factor fixed, substituting its center alone gives $\alpha/B(\mu)$ in place of $\tau=\alpha/\beta$. The relative excess is exactly $nv/(2B(\mu))$. This is positive whenever $n>0$ and $v>0$. The comparison changes a single update.

## A reference without factorization

Conditionally on $m=x$, the precision has posterior $\mathrm{Gamma}(\alpha,B(x))$. Integrating this Gamma kernel leaves

$$
p(x\mid y)\propto \exp[-(x-m_0)^2/(2v_0)]\, B(x)^{-\alpha}.
$$ {#eq:marginal-location-posterior}

We normalize by ratios of composite Simpson sums and average $x$, the squared deviation from the integrated mean, and $\alpha/B(x)$ against the same weights. An interval extending ten prior standard deviations on each side of $m_0$ with 8,192 subintervals gives the main calculation. Enlarging the radius to twelve and doubling the number of subintervals changes each reported moment by less than $10^{-10}$. This is a numerical sensitivity check. It gives no certified error bound.
