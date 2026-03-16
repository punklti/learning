(function () {
  const payloadElement = document.getElementById("lineage-data");
  const payload = JSON.parse(payloadElement.textContent);
  const details = document.getElementById("details-content");
  const searchInput = document.getElementById("search");
  const depthSlider = document.getElementById("depth");
  const depthValue = document.getElementById("depth-value");
  const resetBtn = document.getElementById("reset");

  const nodeElements = payload.nodes.map((n) => ({ data: n }));
  const edgeElements = payload.edges.map((e, idx) => ({
    data: {
      id: `e_${idx}_${e.source}_${e.target}`,
      source: e.source,
      target: e.target,
      relation: e.relation,
    },
  }));

  const cy = cytoscape({
    container: document.getElementById("graph"),
    elements: [...nodeElements, ...edgeElements],
    style: [
      {
        selector: "node",
        style: {
          "background-color": "#0c7a6c",
          label: "data(name)",
          color: "#1f2629",
          "text-valign": "bottom",
          "text-halign": "center",
          "font-size": "9px",
          "text-margin-y": 4,
          width: 20,
          height: 20,
        },
      },
      {
        selector: "node[layer = 'raw']",
        style: { "background-color": "#5c7cfa" },
      },
      {
        selector: "node[layer = 'staging']",
        style: { "background-color": "#20a39e" },
      },
      {
        selector: "node[layer = 'intermediate']",
        style: { "background-color": "#f2c14e" },
      },
      {
        selector: "node[layer = 'mart']",
        style: { "background-color": "#cf5c36" },
      },
      {
        selector: "edge",
        style: {
          width: 1.3,
          "line-color": "#7f8c8d",
          "target-arrow-shape": "triangle",
          "target-arrow-color": "#7f8c8d",
          "curve-style": "bezier",
        },
      },
      {
        selector: ".dim",
        style: {
          opacity: 0.15,
        },
      },
      {
        selector: ".focus",
        style: {
          opacity: 1,
          width: 2.8,
          "line-color": "#111",
          "target-arrow-color": "#111",
        },
      },
    ],
    layout: {
      name: "breadthfirst",
      directed: true,
      spacingFactor: 1.5,
      padding: 25,
    },
  });

  const mapByTarget = new Map();
  payload.column_mappings.forEach((m) => {
    const key = m.target_node;
    if (!mapByTarget.has(key)) mapByTarget.set(key, []);
    mapByTarget.get(key).push(m);
  });

  function showDetails(nodeId) {
    const node = payload.nodes.find((n) => n.id === nodeId);
    const maps = mapByTarget.get(nodeId) || [];
    const lines = [
      `Node: ${node.id}`,
      `Type: ${node.type}`,
      `Layer: ${node.layer}`,
      "",
      "Column mappings:",
    ];

    if (!maps.length) {
      lines.push("No column mappings available.");
    } else {
      maps
        .sort((a, b) => a.target_column.localeCompare(b.target_column))
        .forEach((m) => {
          const src = m.sources
            .map((s) => `${s.source_node}.${s.source_column}`)
            .join(", ");
          lines.push(`- ${m.target_column} <= ${src} [${m.transformation}]`);
        });
    }

    details.textContent = lines.join("\n");
  }

  function highlightFromNode(nodeId, maxDepth) {
    cy.elements().addClass("dim").removeClass("focus");
    const center = cy.getElementById(nodeId);
    center.removeClass("dim").addClass("focus");

    const visited = new Set([nodeId]);
    const queue = [{ id: nodeId, depth: 0 }];

    while (queue.length) {
      const current = queue.shift();
      if (current.depth >= maxDepth) continue;

      const node = cy.getElementById(current.id);
      const connected = node.connectedEdges();
      connected.forEach((edge) => {
        edge.removeClass("dim").addClass("focus");
        const src = edge.data("source");
        const dst = edge.data("target");
        [src, dst].forEach((nextId) => {
          if (!visited.has(nextId)) {
            visited.add(nextId);
            cy.getElementById(nextId).removeClass("dim").addClass("focus");
            queue.push({ id: nextId, depth: current.depth + 1 });
          }
        });
      });
    }
  }

  cy.on("tap", "node", (evt) => {
    const id = evt.target.id();
    showDetails(id);
    highlightFromNode(id, parseInt(depthSlider.value, 10));
  });

  searchInput.addEventListener("input", () => {
    const query = searchInput.value.trim().toLowerCase();
    cy.nodes().forEach((node) => {
      const match = node.id().toLowerCase().includes(query);
      node.style("display", query && !match ? "none" : "element");
    });
    cy.edges().forEach((edge) => {
      const s = cy.getElementById(edge.data("source")).style("display");
      const t = cy.getElementById(edge.data("target")).style("display");
      edge.style("display", s === "none" || t === "none" ? "none" : "element");
    });
  });

  depthSlider.addEventListener("input", () => {
    depthValue.textContent = `Depth: ${depthSlider.value}`;
  });

  resetBtn.addEventListener("click", () => {
    searchInput.value = "";
    details.textContent = "Click a node to inspect lineage.";
    depthSlider.value = "3";
    depthValue.textContent = "Depth: 3";
    cy.elements().removeClass("dim").removeClass("focus");
    cy.nodes().style("display", "element");
    cy.edges().style("display", "element");
    cy.fit();
  });
})();
