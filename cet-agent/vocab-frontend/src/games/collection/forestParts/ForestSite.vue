<script setup lang="ts">
// Map symbols fit in a 100 by 68 grid, with the marker anchored at 50,60.
defineProps<{ site: string }>()
</script>

<template>
  <g class="forest-site" stroke-linejoin="round" stroke-linecap="round">
    <ellipse cx="50" cy="56" rx="46" ry="10" fill="#42644c" opacity=".18" />
    <path d="M5 53 Q29 46 47 51 Q63 42 94 52 Q69 67 5 53" fill="#95ab73" />
    <g v-if="site === '松树林'">
      <g
        v-for="(tree, n) in [
          'translate(21 52) scale(.72)',
          'translate(78 53) scale(.83)',
          'translate(47 58)'
        ]"
        :key="tree"
        :transform="tree"
      >
        <path d="M-3 0 L-1 -33 L3 1Z" fill="#755441" />
        <path
          d="M0 -57 L-13 -31 L-8 -33 L-20 -17 L-11 -20 L-24 -7 Q0 -4 24 -7 L11 -20 L19 -18 L8 -34 L14 -31Z"
          :fill="n === 2 ? '#245550' : '#48846a'"
        />
        <path
          d="M0 -55 L0 -9 L-20 -7 L-3 -22 L-16 -19 L-4 -36 L-10 -34Z"
          fill="#9ab075"
          opacity=".6"
        />
      </g>
    </g>
    <g v-else-if="site === '木桥'">
      <path d="M2 56 Q23 49 97 54 Q61 70 2 56Z" fill="#4ea6ad" />
      <path d="M8 52 Q50 14 91 52 L91 59 Q48 27 9 59Z" fill="#815637" />
      <path
        d="M16 52 V29 M49 35 V13 M84 51 V28 M12 33 Q50 1 89 33 M10 50 Q50 13 91 50"
        stroke="#674732"
        stroke-width="4"
        fill="none"
      />
      <path
        d="M12 48 Q50 12 88 48 M30 57 H44 M55 60 H72"
        stroke="#f9dc90"
        stroke-width="2.5"
        fill="none"
      />
    </g>
    <g v-else-if="site === '池塘' || site === '溪边'">
      <path
        v-if="site === '池塘'"
        d="M9 43 Q5 27 37 27 Q49 16 68 33 Q114 46 83 56 Q33 68 9 43Z"
        fill="#519da3"
      />
      <path
        v-else
        d="M5 40 Q18 32 57 32 T38 21 Q11 13 54 3 Q31 14 59 20 Q94 29 52 39 T86 50 Q110 63 39 66 Q57 58 32 55 T5 40Z"
        fill="#559fa6"
      />
      <path d="M34 40 H52 M44 48 H70 M53 37 H57 M24 44 H29" stroke="#d2f4dc" stroke-width="2" />
      <path
        d="M15 53 L11 24 M21 54 V19 M27 53 L30 32 M82 54 V28 M87 54 L92 21"
        stroke="#245b4b"
        stroke-width="2"
      />
      <path d="M10 28 L9 19 M21 23 V14 M92 24 L93 17" stroke="#a86a36" stroke-width="5" />
    </g>
    <g v-else-if="site === '木屋屋顶'">
      <path d="M13 33 L48 11 L85 34 V56 H13Z" fill="#b3744b" />
      <path d="M13 38 H85 M13 46 H85 M13 54 H85" stroke="#905335" stroke-width="2" />
      <path d="M65 7 H77 V30 H65Z" fill="#714c38" />
      <path d="M6 35 L48 3 L92 35 H78 L48 14 L19 35Z" fill="#28524f" />
      <path d="M31 57 V35 H46 V57Z" fill="#4f453c" />
      <path d="M57 37 H70 V49 H57Z" fill="#ffdd83" />
    </g>
    <g v-else-if="site === '围栏'">
      <path d="M6 29 L93 20 M5 48 L92 39" stroke="#754932" stroke-width="6" />
      <path
        v-for="n in 5"
        :key="n"
        :transform="'translate(' + (n * 18 - 4) + ' ' + (49 - n * 2) + ')'"
        d="M-5 11 V-26 L0 -33 L5 -26 V11Z"
        fill="#c08b51"
        stroke="#775337"
        stroke-width="1.7"
      />
    </g>
    <g v-else>
      <path d="M18 55 V14 H27 V55 M74 55 V14 H83 V55Z" fill="#725339" />
      <path d="M12 18 Q50 -9 90 18 L84 24 Q51 7 17 24Z" fill="#28524f" />
      <path
        d="M27 32 H74 V50 H27Z M29 50 L72 32 M29 32 L72 50"
        fill="none"
        stroke="#ad7547"
        stroke-width="4"
      />
    </g>
  </g>
</template>
