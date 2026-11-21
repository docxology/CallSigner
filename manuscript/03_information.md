# Information in the code and in the selected registry `(INFO)` {#information-representation-and-side-information}

A CallSigner value occupies 128 bits. The uncertainty of its source, the chance of an equality among sampled values, the length of the displayed envelope, and the effort needed to predict a keyed output are separate measurements. Shannon entropy describes uncertainty, Rényi entropy of order two describes equality between independent draws, and min-entropy describes the best single guess [@shannon1948; @renyi1961; @smith2009].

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
Fix an admitted registry with $m$ distinct scoped bindings. For one independently uniform admitted value at that scope, the probability of finding a binding is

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

The lower bound counts the $2^b$ available words, and an agreed enumeration supplies a matching construction. The seven-record Harbor graph can use three-bit local indices if all parties share its exact ordered dictionary. CallSigner carries the 128-bit value in explicit scope, allowing a reader to recover it before selecting a dictionary.

::: {.proposition #prop:resolution-dependence title="Resolution depends on selected data"}
For the member pairs in [@eq:registry-side-information], a decoder supplied with $R$ recovers the record's UUID. Omitting $R$ can leave uncertainty: two independently validated registries in the same scope may bind the same value to different UUIDs. A resolved UUID can likewise have different application titles or relations in independently admitted graphs.
:::

A fixed graph $G$ contributes the relation content when it contains that UUID. An unknown value produces a registry miss. A registry member outside $G$ yields a distinct graph miss. A historical result therefore needs the selected registry digest, graph digest, and evaluation instant as well as the envelope.


## Disclosure from lookup outcomes `(LEAK/whyt)` {#measuring-the-disclosure-of-a-lookup-report}

An observation model says which artifact or field reaches the recipient. The returned status, an exposed UUID, a full graph, and a copied envelope are different observations. An identity prior describes which records the recipient considers probable before receiving the observation. Shannon entropy measures mean uncertainty. Average conditional min-entropy gives the optimal probability of one correct guess [@smith2009; @dodis2008]. When the recipient wants a property such as the record kind, take that property as the quantity to infer. Gain functions generalize this distinction to decisions with graded consequences [@alvim2012].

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

The deterministic map gives $H(O\mid U,Z=z)=0$. For a given $o$, the optimal guess is a member of its class with greatest prior probability. Multiplying the maximum posterior probability by $\Pr(O=o\mid Z=z)$ cancels the normalizer, giving the sum in [@eq:deterministic-report-risk]. The sum contains the greatest prior mass and each of its $k$ terms is bounded by that mass. Merging classes replaces a sum of separate maxima by their joint maximum. It also makes the entropy of the merged report at most that of the original report. Averaging the success probabilities across $z$ gives the unconditional side-information result. The uniform-prior Harbor calculation in [@prop:portfolio-observation] is a special case.

The same portfolio files can disclose different amounts under different priors. Use the seven Harbor candidates and binary hit/miss reports in [@fig:portfolio-information]. As a hypothetical inspection-heavy prior, assign INSPECT probability $13/20$, CHECKLIST $2/20$, and each of the five other identities $1/20$. Field then reports hit with probability $17/20$, Review reports hit with probability $7/20$, and their joint report classes have masses $4/20,13/20,3/20$. Within each class the best guess depends on its heaviest member. [@fig:prior-disclosure] shows both disclosure measures under the two priors.

| Binary report | Uniform information (bits) | Uniform best guess | Inspection-heavy information (bits) | Inspection-heavy best guess |
| --- | ---: | ---: | ---: | ---: |
| Full | 0.000 | $1/7$ | 0.000 | $13/20$ |
| Field | 0.985 | $2/7$ | 0.610 | $14/20$ |
| Review | 0.592 | $2/7$ | 0.934 | $15/20$ |
| Field and Review | 1.449 | $3/7$ | 1.279 | $16/20$ |

: Exact one-guess success and rounded Shannon information for the same Harbor binary outcome classes under two declared priors. Full returns a constant hit. Under a uniform prior Field carries more Shannon information than Review. Under the inspection-heavy prior Review carries more. The observer receives outcome flags only, as in [@fig:portfolio-information]. {#tbl:prior-sensitive-disclosure}

A richer report can refine these classes. If it also yields the canonical UUID on a hit, the hit classes become singletons. If a separately delivered envelope and a complete selected registry already identify the UUID, its conditional uncertainty is zero by [@eq:registry-side-information]. The same public code infrastructure supports all three observations, so each result should identify what the recipient actually sees.

![Observed Harbor status flags under two identity priors. Left, Shannon information in bits. Right, probability of a correct single guess. Field reveals more bits with equal weights and Review reveals more under the declared inspection-heavy prior. Both panels use the same lookup outcomes.](../output/figures/prior-disclosure.png){#fig:prior-disclosure width=96%}
