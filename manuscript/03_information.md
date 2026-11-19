# Information, representation, and side information

A CallSigner value occupies 128 bits. The uncertainty of its source, the chance of an equality among sampled values, the length of the displayed envelope, and the effort needed to predict a keyed output are separate measurements. Shannon entropy describes uncertainty, Rényi entropy of order two describes equality between independent draws, and min-entropy describes the best single guess [@shannon1948; @renyi1961; @smith2009].

## Counting canonical envelopes

::: {.definition #def:information-context title="Context and source distribution"}
Let $C=(N,E,s)$ be the displayed namespace, epoch, and surface. Let $V$ be an admitted value with conditional distribution $p_c$ when $C=c$, and let $Y$ be its canonical envelope. Use $M=2^{128}$ for the size of the raw value space. The all-zero and all-one reserves leave $M-2$ admitted values for each context.
:::

| Surface | Payloads before reserve rejection | Payload code points | Payload UTF-8 bytes |
| --- | ---: | ---: | ---: |
| Proquint | $(2^{16})^{8}$ | 47 | 47 |
| z-base-32 | $32^{25}\cdot 8$ | 26 | 26 |
| Emoji16 | $16^{32}$ | 32 | 96 to 128 |

: All three payload counts are $2^{128}$. Seven separators in a proquint payload carry no value bits. Two canonical zero pad bits restrict the last z-base-32 symbol to eight positions. The anchor uses three UTF-8 bytes and the other fifteen emoji use four. Both byte endpoints have admitted values. {#tbl:representation-accounting}

![UTF-8 budgets for a canonical envelope in namespace harbor at epoch 7. The fixed 22 ASCII bytes include all separators and the checksum. The total is 48 bytes for z-base-32, 69 for proquint, and 118 to 150 for Emoji16. These are wire lengths for the same value space.](../output/figures/information-budget.png){#fig:information-budget width=95%}

Write $n$ for namespace length and $d$ for the number of decimal digits in the epoch. The version, surface, separators, and checksum use $3+1+5+6$ ASCII bytes. With $B_s(V)$ the UTF-8 payload length,

$$
B(Y)=15+n+d+B_s(V).
$$ {#eq:envelope-byte-budget}

In [@fig:information-budget], `harbor` and epoch `7` give $n=6$ and $d=1$. Equation [@eq:envelope-byte-budget] counts bytes rather than display advance or human reading time. Emoji presentation and transcription need separate empirical measures.

::: {.theorem #thm:conditional-information title="Information under canonical rendering"}
For every $c$ of positive probability in [@def:information-context], the canonical codec is a bijection from the admitted values to their envelopes at $c$. The resulting conditional quantities in bits are

$$
\begin{aligned}
H(V\mid Y,C=c)&=0,\\
I(V;Y\mid C=c)&=H(Y\mid C=c)=H(V\mid C=c)\\
&\leq\log_2(M-2).
\end{aligned}
$$ {#eq:rendered-entropy}
:::

The inverse in [@prop:surface-round-trip] recovers $V$ given an envelope. Deterministic rendering supplies the other direction. Entropy therefore agrees on both sides of the bijection and attains its upper bound only for the uniform law on all admitted values. An arbitrarily biased source and a uniform source can occupy the same wire width.

Let $Q$ be the six-symbol public checksum. Its uncertainty given the recovered value and context is

$$
H(Q\mid V,C)=0.
$$ {#eq:checksum-conditional-entropy}

Exactly one of the $32^6$ suffixes passes for a fixed valid body. Thus $2^{-30}$ is the acceptance probability for a uniform independent suffix guess on that body. A deliberate editor can compute the accepted suffix from the modified body. A real transcription model has to specify which bytes or symbols change and how those changes are correlated [@bech32m].

## Collision, reserve, and guessing experiments

::: {.proposition #prop:collision-order-two title="Collision in an independent source model"}
For independent draws $V_1,V_2$ with law $p$, write $H_2(p)$ for order-two Rényi entropy in bits. Then

$$
\Pr(V_1=V_2)=\sum_v p(v)^2=2^{-H_2(p)}.
$$ {#eq:collision-renyi}
:::

::: {.corollary #cor:guessability title="Best guess and pair equality"}
Write $p_{\max}=\max_v p(v)$ and $H_\infty(p)=-\log_2 p_{\max}$. The best fixed guess for one draw succeeds with probability $p_{\max}$. The pair-equality probability satisfies

$$
p_{\max}^{\,2}\leq 2^{-H_2(p)}\leq p_{\max}.
$$ {#eq:guessability-and-collision}
:::

For [@eq:guessability-and-collision], the lower bound retains the largest squared term and the upper bound uses $p(v)^2\leq p_{\max}p(v)$. A uniform source on $k$ values makes both entropy orders $\log_2 k$. Among $q$ independent draws of common law $p$, a union bound over pairs gives $\binom{q}{2} 2^{-H_2(p)}$.

::: {.proposition #prop:prf-issuance-bound title="Issuance collisions under a PRF assumption"}
Use one independently and uniformly sampled seed $K$. Let $F_K(m)$ be HMAC-SHA-256 before truncation, and let $\epsilon_F$ bound its distinguishing advantage against a random 256-bit function for the resources of this experiment. Evaluate at most $q$ distinct admissible frames, allowing a later choice to depend on earlier responses. Let $\mathcal B$ be the event that two raw 128-bit prefixes coincide or that any prefix is reserved. Then

$$
\Pr_{F_K}(\mathcal B)
\;\leq\;
\min\!\left(1,\epsilon_F+
\frac{\binom{q}{2}+2q}{2^{128}}\right).
$$ {#eq:prf-issuance-risk}
:::

In the ideal experiment each newly addressed frame obtains a fresh uniform 256-bit string. Truncating it preserves uniformity of the first 128 bits. The distinguisher truncates its oracle outputs and reports whether $\mathcal B$ occurred. The PRF advantage bounds the change in the event probability when HMAC replaces the ideal function. The ideal union bound adds $1/M$ per pair and $2/M$ per queried frame. The fixed field layout makes distinct valid tuples distinct queries [@thm:frame-injective]. Public HMAC specifications and security analyses motivate the primitive and the conditional model, with proofs sensitive to construction and key assumptions [@rfc2104; @bellare2006; @koblitzmenezes2013; @gazi2014].

For exactly $q$ distinct inputs in the ideal raw model, $1\leq q\leq M$, equality among outputs has the exact probability

$$
\Pr(\text{a collision})=
1-\prod_{i=0}^{q-1}(1-i/M)
\leq \binom{q}{2}/M.
$$ {#eq:collision-product}

At $q=10^5$, the pair term is about $1.47\times10^{-29}$ and the reserve term about $5.88\times10^{-34}$. These quantify events in the ideal raw experiment. Conditioning independent ideal draws on all avoiding the reserves replaces $M$ by $M-2$ in the collision formula. Repeating a frame under one seed repeats its value by design. Operational issuance therefore checks the registry and refuses any reserve or duplicate before enrollment.

![Analytic union bound for pair collisions among independent uniform 128-bit outputs before reserve rejection. Logarithmic axes show the quadratic growth with population. Markers are evaluations of the bound. The separate reserve term and PRF distinguishing term are stated in the text.](../output/figures/ideal-collision-bound.png){#fig:ideal-collision-bound width=95%}

::: {.corollary #cor:fresh-guess-bound title="Prediction at an unseen frame"}
Under the same PRF model, choose a frame absent from the oracle transcript. If the only additional observations are comparisons of up to $a$ candidate values with that frame's raw prefix, the probability of any hit is bounded by

$$
\Pr(\text{hit})\leq
\min\!\left(1,\epsilon_F+\frac{a}{2^{128}}\right).
$$ {#eq:fresh-frame-guessing}
:::

The test for [@eq:fresh-frame-guessing] needs an oracle call for the target frame as well as those used for the transcript. In the random-function experiment the target prefix is uniform given prior responses, so $a$ distinct candidates cover at most $a$ possible values. A registry entry or previously observed envelope can reveal a known issued value. Reusing that value is the separate experiment in [@prop:static-replay]. The same code across different surfaces preserves its recoverable scope and value, making those renderings linkable.

## Resolution with a selected dictionary

For fixed seed and issuance scope $C_0=(N,E)$, the raw value is a deterministic function of $U$. Consider an identity source before reserve rejection. The information about that source carried by $V$, conditional on the seed and scope, satisfies

$$
I(U;V\mid K,C_0)
=H(V\mid K,C_0)
\leq\min\!\left(H(U\mid K,C_0),128\right).
$$ {#eq:derivation-information}

The equality follows from $H(V\mid U,K,C_0)=0$. A fixed key therefore preserves the uncertainty it maps injectively and can lose information through collisions. Computational unpredictability to a party without the key is measured by a different experiment.

Now select a validated registry $R$ and draw $U$ from its member records. Form $Y$ using the value bound to $U$ in $R$ at a matching context and evaluate successful lookups on this support. The uniqueness checks give

$$
H(U\mid Y,C,R)=0.
$$ {#eq:registry-side-information}

::: {.proposition #prop:fixed-width-selection title="Width of a fixed selected dictionary"}
A shared dictionary of $j$ identities admits an injective fixed-width binary index of length $b$ exactly when

$$
b\geq\lceil\log_2 j\rceil.
$$ {#eq:dictionary-width}
:::

The lower bound counts the $2^b$ available words, and an agreed enumeration supplies a matching construction. The seven-record Harbor graph can use three-bit local indices if all parties share its exact ordered dictionary. CallSigner carries the 128-bit value in explicit scope, allowing a reader to recover it before selecting a dictionary.

::: {.proposition #prop:resolution-dependence title="Resolution depends on selected data"}
For the member pairs in [@eq:registry-side-information], a decoder supplied with $R$ recovers the record's UUID. Omitting $R$ can leave uncertainty: two independently validated registries in the same scope may bind the same value to different UUIDs. A resolved UUID can likewise have different application titles or relations in independently admitted graphs.
:::

A fixed graph $G$ contributes the relation content when it contains that UUID. An unknown value produces a registry miss. A registry member outside $G$ yields a distinct graph miss. A historical result therefore needs the selected registry digest, graph digest, and evaluation instant as well as the envelope.
