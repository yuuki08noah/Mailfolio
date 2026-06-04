<script>
  export let data = []; // [{ label, value, color }]
  export let size = 160;

  const cx = size / 2;
  const cy = size / 2;
  const outerR = size * 0.42;
  const innerR  = size * 0.26;

  function toSlices(items) {
    const total = items.reduce((s, d) => s + d.value, 0) || 1;
    let cumAngle = -90; // start at top
    return items.map(d => {
      const pct   = d.value / total;
      const sweep = pct * 360;
      const start = cumAngle;
      const end   = cumAngle + sweep;
      cumAngle    = end;
      return { ...d, pct, start, end };
    });
  }

  function polarXY(angle, r) {
    const rad = angle * (Math.PI / 180);
    return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
  }

  function describeArc(start, end, ro, ri) {
    if (Math.abs(end - start) >= 359.99) end = start + 359.98;
    const s1 = polarXY(start, ro), e1 = polarXY(end, ro);
    const s2 = polarXY(end, ri),   e2 = polarXY(start, ri);
    const lg = (end - start) > 180 ? 1 : 0;
    return [
      `M ${s1.x} ${s1.y}`,
      `A ${ro} ${ro} 0 ${lg} 1 ${e1.x} ${e1.y}`,
      `L ${s2.x} ${s2.y}`,
      `A ${ri} ${ri} 0 ${lg} 0 ${e2.x} ${e2.y}`,
      'Z',
    ].join(' ');
  }

  $: slices = toSlices(data);
  $: total  = data.reduce((s, d) => s + d.value, 0);
</script>

<svg width={size} height={size} viewBox="0 0 {size} {size}">
  {#each slices as s}
    {#if s.value > 0}
      <path d={describeArc(s.start, s.end, outerR, innerR)} fill={s.color} opacity="0.9" />
    {/if}
  {/each}
  <text x={cx} y={cy - 6} text-anchor="middle" font-size="18" font-weight="bold" fill="#111">{total}</text>
  <text x={cx} y={cy + 10} text-anchor="middle" font-size="9" fill="#9ca3af" font-family="monospace">총 이메일</text>
</svg>
