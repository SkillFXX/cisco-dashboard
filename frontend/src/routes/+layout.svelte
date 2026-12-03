<script lang="ts">
	import './layout.css';
	import type { LayoutProps } from './$types';
	import { onMount } from 'svelte';
	import { theme } from '$lib/stores/theme.svelte';
	import OfflineBanner from '$lib/components/OfflineBanner.svelte';

	onMount(() => theme.init());

	let { children }: LayoutProps = $props();
</script>

<svelte:head>
	<title>Cisco Dashboard</title>
	<link rel="icon" type="image/png" href="/icon.png" />
	<link rel="shortcut icon" type="image/png" href="/icon.png" />
</svelte:head>

<OfflineBanner />
{@render children()}
