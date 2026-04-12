<template>
  <div class="flex flex-col items-center justify-center gap-5 py-8">
    <div class="blob-wrap">
      <div class="blob blob-core"></div>
      <div class="blob blob-ghost"></div>
    </div>

    <div class="text-center">
      <p class="text-sm font-semibold text-neutral-200 animate-soft-pulse">
        {{ message || 'Analyzing with LLM...' }}
      </p>
      <p class="text-xs text-neutral-500 mt-1">Parsing signals from the graph</p>
    </div>
  </div>
</template>

<script>
export default {
  name: 'LLMAnimation',
  props: {
    message: {
      type: String,
      default: 'Analyzing with LLM...',
    },
  },
}
</script>

<style scoped>
.blob-wrap {
  position: relative;
  width: 112px;
  height: 112px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.blob {
  position: absolute;
  width: 92px;
  height: 92px;
  border-radius: 54% 46% 38% 62% / 45% 38% 62% 55%;
}

.blob-core {
  background: radial-gradient(circle at 28% 28%, #ffffff 0%, #c4c4c4 35%, #5a5a5a 68%, #2c2c2c 100%);
  box-shadow: 0 0 28px rgba(255, 255, 255, 0.2);
  animation: blobMorph 3.3s ease-in-out infinite;
}

.blob-ghost {
  transform: scale(1.2);
  background: radial-gradient(circle at 28% 28%, rgba(255, 255, 255, 0.22) 0%, rgba(255, 255, 255, 0.05) 45%, rgba(255, 255, 255, 0) 100%);
  filter: blur(8px);
  animation: blobMorphGhost 4.2s ease-in-out infinite;
}

@keyframes blobMorph {
  0% {
    border-radius: 54% 46% 38% 62% / 45% 38% 62% 55%;
    transform: translateY(0) scale(1);
  }
  50% {
    border-radius: 33% 67% 58% 42% / 61% 43% 57% 39%;
    transform: translateY(-3px) scale(1.04);
  }
  100% {
    border-radius: 54% 46% 38% 62% / 45% 38% 62% 55%;
    transform: translateY(0px);
  }
}

@keyframes blobMorphGhost {
  0% {
    border-radius: 54% 46% 38% 62% / 45% 38% 62% 55%;
    opacity: 0.55;
    transform: scale(1.2);
  }
  50% {
    border-radius: 33% 67% 58% 42% / 61% 43% 57% 39%;
    opacity: 0.85;
    transform: scale(1.27);
  }
  100% {
    border-radius: 54% 46% 38% 62% / 45% 38% 62% 55%;
    opacity: 0.55;
    transform: scale(1.2);
  }
}

.animate-soft-pulse {
  animation: textPulse 2.1s ease-in-out infinite;
}

@keyframes textPulse {
  0%, 100% {
    opacity: 0.7;
  }
  50% {
    opacity: 1;
  }
}
</style>
