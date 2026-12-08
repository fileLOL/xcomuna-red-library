# XCOMUNA // RED LIBRARY

Biblioteca PWA estàtica amb catàleg, fitxes wiki, estudis inicials, mapa de connexions i suport per afegir PDF locals.

## Contingut
- `index.html`, `styles.css`, `app.js`: aplicació web.
- `data/books.json`: catàleg de llibres i fonts.
- `llibres/`: pàgines estàtiques generades per llibre (SEO).
- `generate_seo.py`: generador de pàgines, sitemap i metadades.
- `sitemap.xml`, `robots.txt`, `404.html`: fitxers SEO.
- `sw.js`: cache offline de l'app shell.
- `manifest.webmanifest`: manifest PWA.
- `assets/icon.svg`, `assets/og-image.png`, `assets/apple-touch-icon.png`: icones i imatge social.

## Executar localment
Els Service Workers requereixen HTTPS o localhost. No obris `index.html` directament amb `file://`.
Amb Python:
```bash
python -m http.server 8000
```
Després obre http://localhost:8000

També es pot publicar a GitHub Pages, Netlify o Vercel (HTTPS), pujant el contingut d'aquesta carpeta.

## SEO
Després de modificar `data/books.json`, regenera les pàgines i els fitxers SEO:
```bash
python generate_seo.py
```
El script crea `llibres/<id>/index.html` per a cada fitxa (amb JSON-LD, Open Graph i enllaços interns), `sitemap.xml`, `robots.txt`, `404.html`, les imatges socials i injecta el catàleg prerenderitzat i l'ItemList a `index.html` (marcadors `<!--BOOKS:START-->` i `<!--LD:START-->`; no els eliminis).
URL base: `https://xcomuna.vercel.app`. Per canviar-la, edita la constant `BASE` de `generate_seo.py` i les metadades fixes de `index.html`.

## Instal·lar
En obrir la web publicada amb un navegador compatible, utilitza «Instal·lar aplicació» o «Afegeix a la pantalla d'inici».

## PDFs i ús offline
La PWA desa offline el catàleg i els recursos de la interfície. Els PDFs externs continuen allotjats a les seves fonts originals i necessiten connexió. Per tenir una còpia offline, obre la fitxa i utilitza «Afegir el meu PDF» amb una còpia que tinguis dret a conservar. La còpia s'emmagatzema localment al navegador d'aquest dispositiu. Les còpies s'emmagatzemen a IndexedDB; l'espai disponible depèn del navegador i del dispositiu.

No es descarreguen ni s'inclouen al ZIP llibres de tercers protegits per drets d'autor. La inclusió d'una URL no implica que la seva redistribució estigui autoritzada.

## Estat editorial
Les fitxes inclouen resums i estudis inicials. Les etiquetes «Lectura reportada» i «Pendent» reflecteixen l'estat que s'havia comunicat durant la conversa; no són una certificació independent d'aquesta versió. Cal verificar cada PDF i completar la lectura abans de considerar els estudis com a ressenyes basades en el text íntegre.

## Llicències
Codi i disseny d'aquesta plantilla: es poden modificar i reutilitzar. Les obres, textos, portades originals i PDFs enllaçats mantenen els drets dels seus titulars. No redistribueixis fitxers aliens sense permís.
