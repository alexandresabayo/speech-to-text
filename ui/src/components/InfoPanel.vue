<script setup>
import { ref } from 'vue'
import MetadataTab from './MetadataTab.vue'
import LegendTab from './LegendTab.vue'
import ExportsTab from './ExportsTab.vue'

const props = defineProps({
  metadata: {
    type: Object,
    required: true
  },
  displayNames: {
    type: Object,
    default: () => ({})
  },
  transcript: {
    type: Object,
    required: true
  },
  paragraphs: {
    type: String,
    default: null
  }
})

const activeTab = ref('exports')
const isExpanded = ref(false)

function toggleExpand() {
  isExpanded.value = !isExpanded.value
}

function setTab(tab) {
  activeTab.value = tab
  isExpanded.value = true
}
</script>

<template>
  <div data-testid="info-panel" style="margin-bottom: 20px; border: 1px solid #ddd; border-radius: 4px; overflow: hidden;">
    <!-- Header with toggle -->
    <div 
      @click="toggleExpand" 
      style="padding: 10px 15px; background: #f5f5f5; cursor: pointer; display: flex; justify-content: space-between; align-items: center;"
    >
      <span style="font-weight: bold;">ℹ️ Transcript Info</span>
      <span>{{ isExpanded ? '▼' : '▶' }}</span>
    </div>
    
    <!-- Tab navigation -->
    <div v-if="isExpanded" style="display: flex; border-bottom: 1px solid #ddd;">
      <button 
        @click="setTab('metadata')" 
        :style="{
          flex: 1, 
          padding: '10px', 
          background: activeTab === 'metadata' ? '#e0e0e0' : 'white',
          border: 'none',
          cursor: 'pointer',
          fontSize: '14px'
        }"
        data-testid="tab-metadata"
      >
        Metadata
      </button>
      <button 
        @click="setTab('legend')" 
        :style="{
          flex: 1, 
          padding: '10px', 
          background: activeTab === 'legend' ? '#e0e0e0' : 'white',
          border: 'none',
          borderLeft: '1px solid #ddd',
          cursor: 'pointer',
          fontSize: '14px'
        }"
        data-testid="tab-legend"
      >
        Legend
      </button>
      <button 
        @click="setTab('exports')" 
        :style="{
          flex: 1, 
          padding: '10px', 
          background: activeTab === 'exports' ? '#e0e0e0' : 'white',
          border: 'none',
          borderLeft: '1px solid #ddd',
          cursor: 'pointer',
          fontSize: '14px'
        }"
        data-testid="tab-exports"
      >
        Exports
      </button>
    </div>
    
    <!-- Tab content -->
    <div v-if="isExpanded" style="padding: 15px; background: white;">
      <MetadataTab 
        v-if="activeTab === 'metadata'" 
        :metadata="metadata" 
        data-testid="metadata-tab"
      />
      <LegendTab 
        v-if="activeTab === 'legend'" 
        :displayNames="displayNames" 
        data-testid="legend-tab"
      />
      <ExportsTab 
        v-if="activeTab === 'exports'" 
        :metadata="metadata" 
        :displayNames="displayNames" 
        :transcript="transcript" 
        :paragraphs="paragraphs" 
        data-testid="exports-tab"
      />
    </div>
  </div>
</template>
