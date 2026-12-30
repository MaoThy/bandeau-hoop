/* Logos ajoutés à la main. Ils passent toujours avant ceux de MKCentral.

   Pour ajouter une équipe :
   1. déposez l'image dans le dossier logos
   2. ajoutez une ligne ci-dessous, avec le tag exact utilisé dans /war start

   transparent: true  -> le logo n'a pas de fond, il est affiché en entier
   sans "transparent" -> le logo est affiché dans un rond (image carrée conseillée)

   Si deux équipes ont le même tag, vous pouvez aussi pointer vers un logo de MKCentral :
   "TAG": { image: "auto/123.png" },
*/
window.LOGOS_MANUELS = {
  "Hoop": { image: "hoop.png", transparent: true },
  "κω": { image: "kw.png" },
  "KR": { image: "auto/3277.png", transparent: true }, // KartsRapaces (une autre équipe utilise aussi ce tag)
};
