<svelte:options namespace="svg" />

<script lang="ts">
	// Photo (ou initiale) d'un étudiant posée sur un graphique SVG, à la place d'un simple point.
	let {
		x,
		y,
		r = 9,
		photo = null,
		name = "",
		me = false,
		active = false,
		onenter,
		onleave
	}: {
		x: number;
		y: number;
		r?: number;
		photo?: string | null;
		name?: string;
		me?: boolean;
		active?: boolean;
		onenter?: () => void;
		onleave?: () => void;
	} = $props();

	const uid = $props.id();
	let radius = $derived(active ? r + 3 : r);
</script>

<g role="presentation" onpointerenter={() => onenter?.()} onpointerleave={() => onleave?.()} class="cursor-default">
	<defs>
		<clipPath id="avatar-{uid}"><circle cx={x} cy={y} r={radius} /></clipPath>
	</defs>
	<circle cx={x} cy={y} r={radius + 1.5} class={me ? "fill-cyan-500" : "fill-fg/45"} />
	{#if photo}
		<image href={photo} x={x - radius} y={y - radius} width={radius * 2} height={radius * 2} preserveAspectRatio="xMidYMid slice" clip-path="url(#avatar-{uid})" />
	{:else}
		<circle cx={x} cy={y} r={radius} class="fill-app-raised" />
		<text {x} y={y + radius * 0.36} text-anchor="middle" font-size={radius * 1.05} font-weight="700" class="fill-fg">{(name || "?").trim().charAt(0).toUpperCase()}</text>
	{/if}
</g>
