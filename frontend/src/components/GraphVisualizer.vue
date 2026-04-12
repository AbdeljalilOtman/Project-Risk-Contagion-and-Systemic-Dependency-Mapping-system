<template>
  <div class="relative w-full h-full bg-black overflow-hidden">
    <!-- Container -->
    <div ref="containerRef" class="graph-canvas"></div>

    <!-- Stats -->
    <div v-if="nodes.length > 0" class="absolute top-3 left-3 text-xs text-neutral-300 bg-black/85 px-2 py-1 rounded border border-neutral-700">
      {{ nodes.length }} nodes • {{ edges.length }} edges
    </div>

    <!-- Legend -->
    <div v-if="nodes.length > 0" class="absolute bottom-3 right-3 bg-black/85 border border-neutral-700 rounded-lg px-3 py-2 text-[11px] text-neutral-300 space-y-1.5">
      <div class="font-medium text-neutral-200">Legend</div>
      <div class="flex items-center gap-2">
        <span class="inline-block w-2.5 h-2.5 rounded-full bg-emerald-500"></span>
        <span>Sector</span>
      </div>
      <div class="flex items-center gap-2">
        <span class="inline-block w-2.5 h-2.5 rounded-full bg-amber-500"></span>
        <span>Company</span>
      </div>
      <div class="flex items-center gap-2">
        <span class="inline-block w-2.5 h-2.5 rounded-full bg-red-500"></span>
        <span>Institution</span>
      </div>
      <div class="flex items-center gap-2">
        <span class="inline-block w-2.5 h-2.5 rounded-full bg-violet-500"></span>
        <span>RiskFactor</span>
      </div>
    </div>

    <!-- Empty State -->
    <div v-else class="absolute inset-0 flex items-center justify-center">
      <p class="text-neutral-500 text-sm">No graph data</p>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import cytoscape from 'cytoscape'

export default {
  name: 'GraphVisualizer',
  props: {
    nodes: {
      type: Array,
      default: () => [],
    },
    edges: {
      type: Array,
      default: () => [],
    },
    highlightedNodeIds: {
      type: Array,
      default: () => [],
    },
  },
  setup(props) {
    const containerRef = ref(null)
    let cy = null
    let resizeObserver = null

    const applyHighlightedNodes = () => {
      if (!cy) return

      cy.elements().removeClass('highlighted related-node related-edge dimmed')

      if (!props.highlightedNodeIds || props.highlightedNodeIds.length === 0) {
        return
      }

      let relatedNodes = cy.collection()
      let relatedEdges = cy.collection()

      props.highlightedNodeIds.forEach((id) => {
        const node = cy.getElementById(id)
        if (!node || !node.isNode()) return

        node.addClass('highlighted')
        relatedNodes = relatedNodes.union(node)

        const edges = node.connectedEdges()
        relatedEdges = relatedEdges.union(edges)
        relatedNodes = relatedNodes.union(edges.connectedNodes())
      })

      relatedNodes.addClass('related-node')
      relatedEdges.addClass('related-edge')

      cy.nodes().difference(relatedNodes).addClass('dimmed')
      cy.edges().difference(relatedEdges).addClass('dimmed')

      const focusElements = relatedNodes.union(relatedEdges)
      if (focusElements.length > 0) {
        cy.fit(focusElements, 60)
      }
    }

    const renderGraph = async () => {
      await nextTick()

      const container = containerRef.value
      if (!container) return

      if (props.nodes.length === 0) {
        if (cy) {
          cy.destroy()
          cy = null
        }
        return
      }

      // When this component is hidden by v-show, width/height are 0.
      // Defer rendering until ResizeObserver sees a real size.
      if (container.clientWidth === 0 || container.clientHeight === 0) {
        return
      }

      if (cy) {
        cy.destroy()
        cy = null
      }

      const elements = [
        ...props.nodes.map((node) => ({
          data: {
            id: node.id,
            name: node.data?.name || node.id,
            nodeType: String(node.label || 'default').toLowerCase(),
          },
        })),
        ...props.edges.map((edge, idx) => ({
          data: {
            id: `e${idx}`,
            source: edge.source,
            target: edge.target,
          },
        })),
      ]

      cy = cytoscape({
        container,
        elements,
        style: [
          {
            selector: 'node',
            style: {
              'label': 'data(name)',
              'text-valign': 'center',
              'text-halign': 'center',
              'text-wrap': 'ellipsis',
              'text-max-width': '70px',
              'font-size': '9px',
              'color': '#f8fafc',
              'background-color': '#475569',
              'width': '44px',
              'height': '44px',
              'border-width': '1px',
              'border-color': '#050505',
            },
          },
          {
            selector: 'node[nodeType="sector"]',
            style: {
              'background-color': '#10b981',
            },
          },
          {
            selector: 'node[nodeType="company"]',
            style: {
              'background-color': '#f59e0b',
            },
          },
          {
            selector: 'node[nodeType="institution"]',
            style: {
              'background-color': '#ef4444',
            },
          },
          {
            selector: 'node[nodeType="riskfactor"]',
            style: {
              'background-color': '#8b5cf6',
            },
          },
          {
            selector: 'node[nodeType="textchunk"]',
            style: {
              'background-color': '#3b82f6',
              'width': '36px',
              'height': '36px',
              'font-size': '8px',
            },
          },
          {
            selector: 'node.highlighted',
            style: {
              'border-width': '3px',
              'border-color': '#ffffff',
              'z-index': 10,
            },
          },
          {
            selector: 'node.related-node',
            style: {
              'opacity': 1,
            },
          },
          {
            selector: 'edge',
            style: {
              'line-color': '#5a5a5a',
              'target-arrow-color': '#5a5a5a',
              'target-arrow-shape': 'triangle',
              'curve-style': 'bezier',
              'width': '1px',
              'opacity': 0.75,
            },
          },
          {
            selector: 'edge.related-edge',
            style: {
              'line-color': '#93c5fd',
              'target-arrow-color': '#93c5fd',
              'width': '2.5px',
              'opacity': 1,
            },
          },
          {
            selector: '.dimmed',
            style: {
              'opacity': 0.15,
            },
          },
        ],
        layout: {
          name: 'cose',
          animate: false,
          nodeOverlap: 12,
          nodeRepulsion: 60000,
          idealEdgeLength: 110,
          padding: 40,
        },
      })

      cy.on('tap', 'node', (evt) => {
        const id = evt.target.id()
        cy.elements().removeClass('highlighted related-node related-edge dimmed')

        let relatedNodes = cy.collection().union(evt.target)
        const edges = evt.target.connectedEdges()
        let relatedEdges = cy.collection().union(edges)
        relatedNodes = relatedNodes.union(edges.connectedNodes())

        evt.target.addClass('highlighted')
        relatedNodes.addClass('related-node')
        relatedEdges.addClass('related-edge')

        cy.nodes().difference(relatedNodes).addClass('dimmed')
        cy.edges().difference(relatedEdges).addClass('dimmed')
        cy.fit(relatedNodes.union(relatedEdges), 70)
      })

      cy.on('tap', (evt) => {
        if (evt.target === cy) {
          applyHighlightedNodes()
        }
      })

      applyHighlightedNodes()
      cy.fit(cy.elements(), 40)
    }

    const setupResizeObserver = () => {
      if (!containerRef.value || typeof ResizeObserver === 'undefined') return

      resizeObserver = new ResizeObserver(() => {
        if (cy) {
          cy.resize()
          cy.fit(cy.elements(), 40)
        } else {
          renderGraph()
        }
      })

      resizeObserver.observe(containerRef.value)
    }

    onMounted(async () => {
      setupResizeObserver()
      await renderGraph()
    })

    onBeforeUnmount(() => {
      if (resizeObserver) {
        resizeObserver.disconnect()
        resizeObserver = null
      }
      if (cy) {
        cy.destroy()
        cy = null
      }
    })

    watch(
      () => [props.nodes, props.edges],
      async () => {
        await renderGraph()
      },
      { deep: true }
    )

    watch(
      () => props.highlightedNodeIds,
      () => {
        applyHighlightedNodes()
      },
      { deep: true }
    )

    return {
      containerRef,
    }
  },
}
</script>

<style scoped>
.graph-canvas {
  background: #0a0a0a;
  width: 100%;
  height: 100%;
}
</style>
