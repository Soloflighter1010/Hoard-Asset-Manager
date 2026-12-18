<script>
  // What a product not yours yet costs (issue #213), and what it cost before when that changed (was), with New deal
  // (issue #472). Converted to your currency (Convert prices to), the estimate (conv) is the badge and the store's
  // own price is beside it, smaller (issue #451). trend: ' down', ' up' or ''. shared.js's priceModel makes it.
  let { trend = '', conv = '', text, was = '', wasLabel = '', deal = '' } = $props();
</script>

<span class="price{trend}" translate="no">{conv || text}</span>{#if conv}{' '}<span class="store-price" translate="no">{text}</span>{/if}{#if was}{' '}<s class="was" translate="no"><span class="visually-hidden">{wasLabel + ' '}</span>{was}</s>{/if}{#if deal}{' '}<span class="deal-new">{deal}</span>{/if}
