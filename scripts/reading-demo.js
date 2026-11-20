"use strict";

const data = JSON.parse(document.getElementById("reading-data").textContent);
const choice = document.getElementById("query-example");
const surface = document.getElementById("query-surface");
const input = document.getElementById("query-envelope");
const message = document.getElementById("message");
const preview = document.getElementById("reading-preview");
const results = document.getElementById("reading-results");

const outcomes = {
    "typed": "Typed record",
    "registry-only": "Registry binding only",
    "absent": "Absent from registry",
    "out-of-scope": "Out of scope",
};

const views = {
    "FULL": "Complete registry and graph",
    "MAIN GRAPH": "Complete registry with the main-heading graph",
    "MAIN PAIRED": "Main headings in both registry and graph",
};

function element(tag, value) {
    const node = document.createElement(tag);
    node.textContent = value;
    return node;
}

function replay() {
    const label = Object.keys(data.examples).find((name) =>
        Object.values(data.examples[name].envelopes).includes(input.value)
    );
    results.replaceChildren();
    preview.hidden = true;
    input.dataset.surface = label
        ? Object.keys(data.examples[label].envelopes).find((key) => data.examples[label].envelopes[key] === input.value)
        : surface.value;
    if (!label) {
        message.textContent = "This envelope is outside the published browser examples. Use the Python comparison for other inputs.";
        return;
    }
    const location = data.locations[label];
    if (location) {
        const pair = element("span", location.emoji_prefix);
        pair.setAttribute("aria-hidden", "true");
        preview.replaceChildren(`Reading label · ${label} ${location.number} `, pair);
        preview.hidden = false;
    }
    const row = data.comparison.rows.find((item) => item.label === label);
    message.textContent = label + " · " + row.namespace + "/" + row.epoch
        + " · evaluation " + data.comparison.at;

    for (const [index, view] of data.comparison.columns.entries()) {
        const cell = row.cells[index];
        const card = document.createElement("article");
        card.dataset.outcome = cell.status;
        card.append(element("h3", view.label), element("p", views[view.label]),
            element("strong", outcomes[cell.status]));
        if (cell.canonical_id) card.append(element("p", cell.callsign + " · " + cell.canonical_id));
        if (cell.status === "typed" && location) {
            const link = element("a", "Open " + label + " in the manuscript");
            link.href = "index.html#" + location.anchor;
            card.append(element("p", cell.title), link);
        }
        const pins = element("small", "Registry " + view.registry_sha256.slice(0, 12)
            + " · graph " + view.graph_sha256.slice(0, 12));
        card.append(element("p", ""));
        card.lastElementChild.append(pins);
        results.append(card);
    }
}

function selectExample() {
    input.value = data.examples[choice.value].envelopes[surface.value];
    replay();
}

choice.value = "LEAK";
document.getElementById("copy-envelope").addEventListener("click", async () => {
    try {
        await navigator.clipboard.writeText(input.value);
        message.textContent = "Envelope copied.";
    } catch {
        input.focus();
        input.select();
        message.textContent = "Envelope selected. Copy it to share.";
    }
});
choice.addEventListener("change", selectExample);
surface.addEventListener("change", selectExample);
document.getElementById("reading-form").addEventListener("submit", (event) => {
    event.preventDefault();
    replay();
});
selectExample();
