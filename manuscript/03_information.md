# Information, representation, and side information

The 128-bit width fixes an identifier space. A probability model determines how much uncertainty a particular source has in that space. The display channel, valid payload count, digest strength, and statistical error rate answer different questions. Shannon's entropy and the order-two entropy of Rényi let us state which question each bound answers [@shannon1948; @renyi1961].

## Counting the valid renderings

::: {.definition #def:information-context title="Context and source distribution"}
Fix the displayed context $C=(N,E,s)$, comprising a namespace, an epoch, and a surface. Let $V$ be an admitted code value with any finite distribution $p_C$ conditional on $C$. Let $Y$ be the complete canonical envelope produced from $C$ and $V$. Let $M=2^{128}$ denote the entire raw word space, including the two reserved values.
:::

Use [@def:information-context] when interpreting the sizes in [@tbl:representation-accounting] and the blocks in [@fig:information-budget]. The table counts reversible encodings before applying reserved-value rejection. Every surface loses exactly two members at that final constraint.

| Surface | Count before rejection | Payload code points | Payload UTF-8 bytes |
| --- | ---: | ---: | ---: |
| Proquint | $(2^{16})^{8}$ | 47 | 47 |
| z-base-32 | $32^{25}\cdot 8$ | 26 | 26 |
| Emoji16 | $16^{32}$ | 32 | 96 to 128 |

: Representation accounting for the same 16 bytes. The seven hyphens in proquint encode no value bits. Two fixed zero bits restrict the last z-base-32 symbol to eight of its 32 alphabet positions. The anchor takes three bytes in UTF-8 and the other 15 emoji take four. Both byte endpoints have admitted values. {#tbl:representation-accounting}

![UTF-8 envelope widths for namespace harbor and epoch 7. All three rows include the fixed 22-byte overhead with checksum. Base-32 and proquint total 48 and 69 bytes. Emoji total 118 to 150 bytes. For fixed context, canonical rendering preserves the value and the checksum adds no conditional entropy.](../output/figures/information-budget.png){#fig:information-budget width=95%}

Write $n$ for the ASCII namespace length and $d$ for the number of decimal digits in the epoch. The fixed ASCII material uses three version characters, one surface tag, five separators, and six checksum characters. If $B_s(V)$ is the payload length in UTF-8 bytes, the envelope measurement is

$$
B(Y)=15+n+d+B_s(V).
$$ {#eq:envelope-byte-budget}

For the worked case with namespace harbor and epoch 7, [@eq:envelope-byte-budget] gives 22 bytes of context and checksum. Its three envelope widths are 69, 48, and 118 to 150 bytes respectively. The emoji count concerns code points and bytes. UI glyph widths and perceived units depend on display and reading conditions.

## What the checksum and surface preserve

::: {.theorem #thm:conditional-information title="Information under canonical rendering"}
For a distribution as in [@def:information-context], canonical rendering is a bijection between admitted $V$ and its image at each fixed $C$. Consequently,

$$
\begin{aligned}
H(V\mid Y,C)&=0,\\
I(V;Y\mid C)&=H(Y\mid C)=H(V\mid C)\leq \log_2(M-2).
\end{aligned}
$$ {#eq:rendered-entropy}
:::

For [@eq:rendered-entropy], apply [@prop:surface-round-trip] to recover $V$ given $Y$ and $C$. In the other direction $Y$ is deterministic given $V$ and $C$. Both conditional terms in the entropy chain rule vanish in their respective directions. A biased or singleton source can fill the same number of display characters with less uncertainty. The upper bound holds because the valid alphabet has $M-2$ values and a uniform distribution maximizes entropy on a fixed finite support.

Let $Q$ be the six-character checksum. The implementation writes a public deterministic function of $V$ and $C$. For that checksum,

$$
H(Q\mid V,C)=0.
$$ {#eq:checksum-conditional-entropy}

The 30 checksum bits in [@eq:checksum-conditional-entropy] provide redundancy. A uniform independent six-symbol guess for one fixed body matches its accepted suffix with probability $2^{-30}$. A sender with the body and the public function can produce the accepted suffix directly. Error rates for transcription require a specified model for substitutions, insertions, deletions, and correlated errors, or measured outcomes for the target channel.

## Collision and selection

::: {.proposition #prop:collision-order-two title="Collision in an independent source model"}
For independent draws $V_1,V_2$ with the same law $p$, let $H_2(p)$ be its order-two Rényi entropy in bits and let $p_{\max}$ be the largest atom of $p$. Then

$$
\Pr(V_1=V_2)=\sum_v p(v)^2=2^{-H_2(p)}.
$$ {#eq:collision-renyi}
:::

Each equality event in [@eq:collision-renyi] is a disjoint union over candidate values. The largest mass determines the probability of success for one best guess. Define the order-infinity entropy by $H_\infty(p)=-\log_2 p_{\max}$.

::: {.corollary #cor:guessability title="Best guess and collision probability"}
For one draw with law $p$, the best fixed guess succeeds with probability $2^{-H_\infty(p)}$. For two independent draws, the pair-equality probability satisfies

$$
p_{\max}^{\,2}\leq 2^{-H_2(p)}\leq p_{\max}.
$$ {#eq:guessability-and-collision}
:::

The left inequality in [@eq:guessability-and-collision] retains the largest squared term in [@eq:collision-renyi]. The right inequality replaces one factor in each $p(v)^2$ by $p_{\max}$ and uses $\sum_v p(v)=1$. With $p$ uniform on $k$ supported values both entropy orders are $\log_2 k$. For a skewed source the most frequent value and the pair-collision probability give separate quantities.

For $j$ independent draws with common law, [@prop:collision-order-two] and the union bound yield $\binom{j}{2} 2^{-H_2(p)}$. Before reserve rejection, an ideal uniform model has $H_2(p)=128$. For $1\leq j\leq M$, the independent uniform model gives the exact complement product.

$$
\Pr(\text{a collision})=1-\prod_{i=0}^{j-1}(1-i/M)
\leq \binom{j}{2}/M.
$$ {#eq:collision-product}

[@fig:ideal-collision-bound] plots the upper bound in [@eq:collision-product]. Its assumptions match the framed distinct inputs in [@prop:collision-bound]. One raw uniform draw hits a reserve with probability $2/M$. Conditioning independent draws on each avoiding both reserves replaces $M$ by $M-2$. Operational issuance refuses a reserve or duplicate and requires an explicit enrollment decision. Repeating the same input under the same key repeats its output, violating the independent-draw premise. HMAC's keyed pseudorandomness assumption concerns computational distinguishability and differs from a measurement of seed entropy or a guarantee about a concrete registry [@bellare1996].

![Analytic upper bound for an ideal 128-bit uniform source. The log axes show the union bound for distinct inputs under independent raw draws before reserve rejection. Marked sizes are evaluations of the analytic bound.](../output/figures/ideal-collision-bound.png){#fig:ideal-collision-bound width=95%}

## Lookup is decoding with a selected dictionary

The result in [@thm:conditional-information] concerns recovery of $V$. Identity lookup consumes an additional input. Let $R$ be the explicitly selected, validated registry. Draw $U$ from its members and form $Y$ from the value that $R$ binds to $U$ in the matching context. The unique binding check makes the following conditional statement true on that support.

$$
H(U\mid Y,C,R)=0.
$$ {#eq:registry-side-information}

In [@eq:registry-side-information], the registry supplies the inverse dictionary for members. The equation has a domain restriction. An unknown value yields no member. A fixed project graph $G$ can then supply its application record and finite typed neighborhood by the recovered UUID. The code supplies a lookup key and the selected data supplies the relationship content. The Harbor example illustrates the join and the exact conditions for a closed project view.

::: {.proposition #prop:fixed-width-selection title="Width of a fixed selected dictionary"}
A shared dictionary with $j$ distinct identities can be encoded injectively by $b$ binary digits per identity exactly when

$$
b\geq\lceil\log_2 j\rceil.
$$ {#eq:dictionary-width}
:::

An injective map needs at least $j$ distinct words among $2^b$ possibilities. If there are enough words, indexing an agreed enumeration from zero constructs the map. [@eq:dictionary-width] gives three bits for the seven-record Harbor fixture. Such indices depend on the exact dictionary and ordering. CallSigner carries the full 128-bit value with explicit scope, so each validated surface remains decodable before a registry is selected.

::: {.proposition #prop:resolution-dependence title="Determinism requires selected data"}
If $R$ varies, the conditional statement [@eq:registry-side-information] remains valid on admitted member pairs. A consumer that omits $R$ may face uncertainty about $U$, since independently valid snapshots can assign the same code value in the same scope to different UUIDs. The same reasoning applies to a graph-derived record when $G$ varies.
:::

[@prop:resolution-dependence] motivates retaining both digest pins with a result whose interpretation needs to be reproduced.
