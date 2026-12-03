# Information in the code and in the selected registry `(INFO)` {#information-representation-and-side-information}

A CallSigner value occupies 128 bits. Here we ask how much space it takes to encode, how likely independently drawn values are to coincide, and what a recipient can infer from a lookup. The analyses use different observations and distributions. Shannon entropy describes uncertainty, Rényi entropy of order two governs equality between independent draws, and min-entropy describes the best single guess. [@shannon1948; @renyi1961; @smith2009]

## Code capacity and visible context `(CAPACITY/woej)` {#counting-canonical-envelopes}

::: {.definition #def:information-context title="Context and source distribution"}
Let $C=(N,E,s)$ be the displayed namespace, epoch, and surface. Let $V$ be an admitted value with conditional distribution $p_c$ when $C=c$, and let $Y$ be its canonical envelope. Use $M=2^{128}$ for the size of the raw value space. The all-zero and all-one reserves leave $M-2$ admitted values for each context.
:::

| Surface | Payloads before reserve rejection | Payload code points | Payload UTF-8 bytes |
| --- | ---: | ---: | ---: |
| Proquint | $(2^{16})^{8}$ | 47 | 47 |
| z-base-32 | $32^{25}\cdot 8$ | 26 | 26 |
| Emoji16 | $16^{32}$ | 32 | 96 to 128 |

: All three payload counts are $2^{128}$. Seven separators in a proquint payload carry no value bits. Two canonical zero pad bits restrict the last z-base-32 symbol to eight positions. The anchor uses three UTF-8 bytes and the other fifteen emoji use four. Both byte endpoints have admitted values. {#tbl:representation-accounting}

![Complete UTF-8 envelope lengths for namespace harbor and epoch 7. Each row starts with 22 fixed ASCII bytes. The hatched segment shows how four-byte symbols can add up to 32 bytes to the minimum emoji16-v1 length.](../output/figures/information-budget.png){#fig:information-budget width=95%}

Write $n$ for namespace length and $d$ for the number of decimal digits in the epoch. The version, surface, separators, and checksum use $3+1+5+6$ ASCII bytes. With $B_s(V)$ the UTF-8 payload length,

$$
B(Y)=15+n+d+B_s(V).
$$ {#eq:envelope-byte-budget}

In [@fig:information-budget], the illustrated case has $n=6$ and $d=1$. Equation [@eq:envelope-byte-budget] counts bytes rather than display advance or human reading time. Emoji presentation and transcription need separate empirical measures.

The namespace permits 1 to 32 ASCII characters, and the epoch permits 1 to 10 decimal digits. The fixed portion therefore ranges from 17 to 57 bytes. Complete envelope lengths are 64 to 104 bytes for proquint, 43 to 83 for z-base-32, and 113 to 185 for Emoji16. The maximum complete length in code points is 104, attained by proquint. Emoji16 has 32 payload code points throughout its byte range.

Consider an observer who knows a fixed context $c$ and receives only the complete UTF-8 byte count $L=B(Y)$. For the two ASCII surfaces, $L$ is constant at fixed $c$. For Emoji16, let $A$ count the anchor symbols in an envelope. Then $B_e(V)=128-A$. For a uniform draw over admitted values, the number $N_a$ of values with exactly $a$ anchors and its corresponding probability are

$$
N_a=\binom{32}{a}15^{32-a}-2\mathbf{1}_{a=0},
\qquad
\Pr(A=a\mid C=c)=\frac{N_a}{M-2},
\qquad 0\leq a\leq32.
$$ {#eq:emoji-length-classes}

Each value is a sequence of 32 nibbles. Choose the $a$ anchor positions and allow fifteen other symbols at each remaining position. Both reserved values contain zero anchors, which accounts for the subtraction. Under the uniform law the conditional value given $A=a$ is uniform over the $N_a$ values. Since $L$ and $A$ determine each other at fixed $c$, the conditional entropy and mean success probability $P_{\mathrm{guess}}$ of a single best guess are

$$
\begin{aligned}
H(V\mid L,C=c)&=\sum_{a=0}^{32}\frac{N_a}{M-2}\log_2 N_a,\\
P_{\mathrm{guess}}(V\mid L,C=c)&=\frac{33}{M-2}.
\end{aligned}
$$ {#eq:emoji-length-disclosure}

All 33 lengths occur. Each contributes $1/(M-2)$ to the mean guess probability, because its probability is $N_a/(M-2)$ and its best guess succeeds with probability $1/N_a$. The byte count conveys about 2.427 bits of Shannon information, the entropy of the length distribution in [@eq:emoji-length-classes]. The one-guess probability rises by a factor of 33 from its uniform prior value. The shortest length identifies the single all-anchor value under this observation. These calculations concern exact envelope lengths and a specified prior. Transport framing and actual issuance distributions determine which length classes a recipient can distinguish and how often they occur.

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

Exactly one of the $32^6$ suffixes passes for a fixed valid body. Thus $2^{-30}$ is the acceptance probability for a uniform independent suffix guess on that body. The checksum is publicly computable. Any claim about accidental transcription errors also needs a model of which symbols change and how those changes are correlated. [@bech32m]

::: {.proposition #prop:envelope-metadata-information title="Visible context carries its own information"}
Let $X$ be the identity, record property, or other finite variable being inferred. Let $Z$ be any side information already available to an observer. The context $C=(N,E,s)$ may depend on $X$ or $Z$. For canonical envelope $Y$,

$$
I(X;Y\mid Z)=I(X;C\mid Z)+I(X;V\mid C,Z).
$$ {#eq:envelope-context-information}
:::

The envelope and $(C,V)$ determine one another, so [@eq:envelope-context-information] follows by the chain rule. An observer who already knows a fixed context learns only through the value. When a namespace describes a project or a surface choice correlates with a recipient, the context itself can convey information. For example, if a sender always uses a voice envelope for an audio handoff and a Base32 envelope for a written one, the tag reveals which workflow was used even if the value distribution is the same in both. The public checksum is a function of this visible information. Correlation through persistent identifiers and contextual metadata is a protocol privacy concern [@rfc6973].

## Collision, reserve, and guessing bounds `(BUDGET/bmtg)` {#collision-reserve-and-guessing-experiments}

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

::: {.proposition #prop:scope-collision-budget title="Collision and reserve budget by lookup scope"}
Let $q_c$ bound the distinct framed derivations made in each scope $c=(N,E)$ under the model in [@prop:prf-issuance-bound]. Define failure as a duplicate raw prefix within one scope or any reserved raw prefix. With $M=2^{128}$,

$$
\Pr(\text{failure})\leq
\min\!\left(1,\epsilon_F+
\frac{\sum_c\binom{q_c}{2}+2\sum_c q_c}{M}\right).
$$ {#eq:scope-collision-budget}

For fixed frame lists with $q_c\leq M-2$ in every scope, the ideal probability of no failure is $\prod_c\prod_{i=0}^{q_c-1}(1-(i+2)/M)$.
:::

After $i$ distinct admitted raw values in a scope, exactly $i+2$ raw values are forbidden for its next independent ideal draw. This gives the product for fixed lists. The conditional probability is at most $(i+2)/M$ for that next query even when its unqueried frame is chosen from the prior transcript. Sum these probabilities up to each budget to obtain [@eq:scope-collision-budget] in the ideal experiment. A single oracle distinguisher tests the complete event to transfer the bound to HMAC. The dictionary key includes namespace and epoch. Equal raw values across different scopes are different lookup keys.

| Allocation of 100,000 distinct frames | Within-scope pairs | Ideal pair-term bound | Ideal reserve-term bound |
| --- | ---: | ---: | ---: |
| One scope of 100,000 | 4,999,950,000 | $1.469\times10^{-29}$ | $5.877\times10^{-34}$ |
| 100 scopes of 1,000 each | 49,950,000 | $1.468\times10^{-31}$ | $5.877\times10^{-34}$ |

: Collision budget for two allocations of the same derivation count. The pair terms count only within-scope pairs and the reserve term counts every queried frame. These are the ideal terms in [@eq:scope-collision-budget]. The computational term depends on the derivation resources and key assumptions. {#tbl:scope-collision-budget}

::: {.corollary #cor:blind-registry-hit title="Independent random lookup and a fixed roster"}
Fix an admitted registry with $m$ distinct scoped bindings. Draw one value independently and uniformly from the admitted value space at that scope. The probability of finding a binding is

$$
\Pr(\text{binding})=\frac{m}{M-2}.
$$ {#eq:blind-registry-hit}
:::

Exactly $m$ values out of the $M-2$ admitted values have entries. A seven-record registry therefore gives a blind hit probability of about $2.057\times10^{-38}$. This experiment fixes the registry and samples a value independently. The unseen-frame experiment in [@eq:fresh-frame-guessing] fixes a target frame and samples its unobserved output. A copied envelope with a known binding gives that binding when replayed under the same selected conditions [@prop:static-replay].

## What a selected dictionary reveals `(DICT/zi3b)` {#resolution-with-a-selected-dictionary}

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

The lower bound counts the $2^b$ available words, and an agreed enumeration supplies a matching construction. Seven entries fit in a three-bit local index when all parties share the same ordered dictionary. CallSigner carries the 128-bit value in explicit scope, allowing a reader to recover it before selecting a dictionary.

::: {.proposition #prop:resolution-dependence title="Resolution depends on selected data"}
For the member pairs in [@eq:registry-side-information], a decoder supplied with $R$ recovers the record's UUID. Omitting $R$ can leave uncertainty: two independently validated registries in the same scope may bind the same value to different UUIDs. A resolved UUID can likewise have different application titles or relations in independently admitted graphs.
:::

A fixed graph $G$ contributes the relation content when it contains that UUID. An unknown value produces a registry miss. A registry member outside $G$ yields a distinct graph miss. A historical result therefore needs the selected registry digest, graph digest, and evaluation instant as well as the envelope.


## Disclosure from lookup outcomes `(LEAK/whyt)` {#measuring-the-disclosure-of-a-lookup-report}

The observation model specifies exactly which artifact or field reaches the recipient. A status flag, returned UUID, full graph, and copied envelope define different observations. An identity prior weights the candidate records before the recipient receives the observation. Shannon entropy measures uncertainty. Average conditional min-entropy is the negative logarithm of the optimal one-guess probability. [@smith2009; @dodis2008]

For a question about a property such as record kind, use the joint distribution of that property and the report. If several UUIDs with the same kind give different reports, the report retains uncertainty after conditioning on kind. The disclosure calculation must include that conditional uncertainty. Gain functions extend the analysis to decisions with graded consequences. [@alvim2012]

::: {.definition #def:report-observation title="One-guess probability after a report"}
For finite variables $X$ and $W$, write $P_{\mathrm{guess}}(X\mid W)=\sum_w\max_x\Pr(X=x,W=w)$. This is the probability of a correct single guess when the guess can depend on $w$. The corresponding average conditional min-entropy in bits is $-\log_2 P_{\mathrm{guess}}(X\mid W)$. Taking $W$ constant gives the prior one-guess probability $\max_x\Pr(X=x)$.
:::

::: {.theorem #thm:report-refinement title="What report refinement can reveal"}
Fix side information $Z=z$ of positive probability and write $p_z(u)=\Pr(U=u\mid Z=z)$. Observe a deterministic report $O=f_z(U)$ from a finite catalogue. Let $F_o$ be the set of identities with positive $p_z$ that map to $o$, and let $k$ count the nonempty $F_o$. Then

$$
\begin{aligned}
I(U;O\mid Z=z)&=H(O\mid Z=z),\\
P_{\mathrm{guess}}(U\mid O,Z=z)&=\sum_o\max_{u\in F_o} p_z(u),\\
0\leq\log_2\!\frac{P_{\mathrm{guess}}(U\mid O,Z=z)}{\max_u p_z(u)}
&\leq\log_2 k.
\end{aligned}
$$ {#eq:deterministic-report-risk}

If a public deterministic function merges some report classes, both information and one-guess probability can only decrease.
:::

The deterministic map gives $H(O\mid U,Z=z)=0$. For a given $o$, the optimal guess is a member of its class with greatest prior probability. Multiplying the maximum posterior probability by $\Pr(O=o\mid Z=z)$ cancels the normalizer, giving the sum in [@eq:deterministic-report-risk]. The sum contains the greatest prior mass and each of its $k$ terms is bounded by that mass. Merging classes replaces a sum of separate maxima by their joint maximum. It also makes the entropy of the merged report at most that of the original report. Averaging the success probabilities across $z$ gives the unconditional side-information result. The uniform-catalogue model in [@prop:portfolio-observation] is a special case.

A richer report can refine these classes. If it also yields the canonical UUID on a hit, the hit classes become singletons. If a separately delivered envelope and a complete selected registry already identify the UUID, its conditional uncertainty is zero by [@eq:registry-side-information]. The same public code infrastructure supports all three observations, so each result should identify what the recipient actually sees.

For a second deterministic report $T$ with two outcomes on the same identity, let $m_{o,b}$ be the largest prior mass $p_z(u)$ in the part of $F_o$ with $T=b$. Take $m_{o,b}=0$ for an empty part. The exact gain in one-guess success over the first report is

$$
P_{\mathrm{guess}}(U\mid O,T,Z=z)-P_{\mathrm{guess}}(U\mid O,Z=z)
=\sum_o\min(m_{o,0},m_{o,1}).
$$ {#eq:binary-report-guess-gain}

The joint report permits a best guess for each part, so each old class contributes the sum of its two maxima. Before refinement, the same class contributes their maximum. Repeating a flag already determined by the first report gives zero gain. A flag that splits a class adds the smaller maximum from its two parts. The corresponding Shannon gain is $H(T\mid O,Z=z)$ by the chain rule, so the masses of the full parts determine that gain.

To separate the retained fraction from prior mass, take $m$ candidate identities, of which $s$ would yield a hit, with $0<s<m$. Assign total probability $\alpha$ to hits and distribute the mass uniformly within each of the two classes. Write $h_2(\alpha)=-\alpha\log_2\alpha-(1-\alpha)\log_2(1-\alpha)$ for binary entropy, with zero terms taken by continuity. The hit/miss flag conveys $h_2(\alpha)$ bits. If the report also shows the UUID on a hit, its information about the identity is $h_2(\alpha)+\alpha\log_2 s$. The missed identities remain uniform in a class of size $m-s$, so the latter report leaves $(1-\alpha)\log_2(m-s)$ bits of mean uncertainty. A uniform catalogue sets $\alpha=s/m$, and its hit/miss information tends to zero as $s/m$ tends to zero. A prior with fixed $0<\alpha<1$ keeps that information positive even when hits occupy a vanishing fraction of the catalogue.

The worked portfolio comparison applies [@thm:report-refinement] to two explicit priors and the same selected files [@tbl:prior-sensitive-disclosure].
