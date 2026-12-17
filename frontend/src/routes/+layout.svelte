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
	<link rel="icon" type="image/svg+xml" href="/favicon.svg?v=2" />
	<link rel="icon" type="image/png" sizes="256x256" href="/favicon.png?v=2" />
	<link rel="shortcut icon" href="/favicon.ico?v=2" />
</svelte:head>

<OfflineBanner />
{@render children()}
