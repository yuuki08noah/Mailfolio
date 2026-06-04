<script>
  export let scores = {}; // { collaboration, technical_depth, communication, growth_trajectory, diversity }
  export let size = 220;

  const axes = [
    { key: 'collaboration',      label: '협업' },
    { key: 'technical_depth',    label: '기술 깊이' },
    { key: 'communication',      label: '소통' },
    { key: 'growth_trajectory',  label: '성장성' },
    { key: 'diversity',          label: '다양성' },
  ];

  const n = axes.length;
  const cx = size / 2;
  const cy = size / 2;
  const r  = size * 0.36;

  function polarToXY(angle, radius) {
    const rad = (angle - 90) * (Math.PI / 180);
    return { x: cx + radius * Math.cos(rad), y: cy + radius * Math.sin(rad) };
  }

  function buildPolygon(vals, scale = 1) {
    return vals.map((v, i) => {
      const angle = (360 / n) * i;
      const pt = polarToXY(angle, (v / 100) * r * scale);
      return `${pt.x},${pt.y}`;
    }).join(' ');
  }

  function gridPolygon(pct) {
    return Array.from({ length: n }, (_, i) => {
      const angle = (360 / n) * i;
      const pt = polarToXY(angle, r * pct);
      return `${pt.x},${pt.y}`;
    }).join(' ');
  }

  $: values = axes.map(a => scores[a.key] ?? 60);
  $: dataPolygon = buildPolygon(values);
</script>

<svg width={size} height={size} viewBox="0 0 {size} {size}" class="overflow-visible">
  <!-- Grid rings -->
  {#each [0.25, 0.5, 0.75, 1] as pct}
    <polygon
      points={gridPolygon(pct)}
      fill="none"
      stroke="#e5e7eb"
      stroke-width="1"
    />
  {/each}

  <!-- Axis lines -->
  {#each axes as ax, i}
    {@const angle = (360 / n) * i}
    {@const end = polarToXY(angle, r)}
    <line x1={cx} y1={cy} x2={end.x} y2={end.y} stroke="#e5e7eb" stroke-width="1" />
  {/each}

  <!-- Data polygon -->
  <polygon
    points={dataPolygon}
    fill="rgba(0,0,0,0.08)"
    stroke="#000"
    stroke-width="2"
    stroke-linejoin="round"
  />

  <!-- Data dots -->
  {#each values as val, i}
    {@const angle = (360 / n) * i}
    {@const pt = polarToXY(angle, (val / 100) * r)}
    <circle cx={pt.x} cy={pt.y} r="4" fill="#000" />
  {/each}

  <!-- Labels -->
  {#each axes as ax, i}
    {@const angle = (360 / n) * i}
    {@const pt = polarToXY(angle, r + 22)}
    <text
      x={pt.x}
      y={pt.y}
      text-anchor="middle"
      dominant-baseline="middle"
      font-size="11"
      font-family="monospace"
      fill="#6b7280"
    >{ax.label}</text>
  {/each}
</svg>
