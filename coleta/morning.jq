(.curadoria | [.. | objects | ((.ids // [])[]), (.id // empty)]) as $ids
| {curadoria,
   n_noticias: (.noticias | length), n_cvm: (.cvm | length),
   noticias: [.noticias[] | select(.id as $i | $ids | index($i)) | {id, fonte, titulo, link, publicado, watchlist}],
   cvm: [.cvm[] | select(.id as $i | $ids | index($i)) | {id, empresa, categoria, assunto, entregue, link, watchlist}]}
