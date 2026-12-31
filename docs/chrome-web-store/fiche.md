# Fiche du Chrome Web Store

Textes et images à copier dans la [console du Store](https://chrome.google.com/webstore/devconsole).
L'archive à envoyer est `Lasso-extension.zip`, jointe à chaque release : le Store exige un numéro
de version plus grand à chaque envoi, et elle porte celui de l'application.

Une fois l'extension publiée, mettre son adresse dans `EXTENSION_STORE_URL`
(`ytdlgui/updater.py`) : Lasso la proposera en premier, au-dessus de l'installation à la main.

> **Risque de refus.** Le Store refuse les extensions qui facilitent le téléchargement de vidéos
> YouTube ([règles](https://developer.chrome.com/docs/webstore/troubleshooting)). Celle-ci envoie
> aussi les pages YouTube à Lasso. Ne pas le cacher aux relecteurs : une fiche trompeuse est un
> motif de refus de plus, et peut coûter le compte développeur. La solution propre serait que la
> version du Store n'accepte pas les pages YouTube.

## Fiche

- **Catégorie :** Outils
- **Icône :** `extension/icons/128.png`
- **Captures (1280 x 800) :** `capture-1-envoyer.png`, `capture-2-autoriser.png`
- **Petite image promotionnelle (440 x 280) :** `vignette-440x280.png`
- **Site web :** https://github.com/Kronys256/lasso-video-downloader

Le nom et le résumé viennent de l'extension (`_locales`), dans chaque langue.

### Description (français)

Envoie la page ouverte à Lasso, l'application gratuite et open source qui télécharge des vidéos sur votre ordinateur.

L'application Lasso est nécessaire : l'extension ne télécharge rien elle-même. https://github.com/Kronys256/lasso-video-downloader

- Un clic pour télécharger la vidéo de la page, ou l'ajouter à la file de Lasso.
- Pour les vidéos qui demandent d'être connecté, l'extension peut joindre les cookies du site, avec votre accord, site par site.
- Les données vont uniquement à l'application Lasso de votre ordinateur, jamais à un serveur.
- Vous autorisez votre navigateur une fois dans Lasso, avec un code à vérifier.

Ne téléchargez que des contenus que vous avez le droit de télécharger.

### Description (anglais)

Sends the open page to Lasso, the free and open source app that downloads videos on your computer.

The Lasso app is required: the extension does not download anything by itself. https://github.com/Kronys256/lasso-video-downloader

- One click to download the page's video, or add it to Lasso's queue.
- For videos that require you to be signed in, the extension can include the site's cookies, with your consent, site by site.
- Data only goes to the Lasso app on your computer, never to a server.
- You allow your browser once in Lasso, with a code to check.

Only download content you have the right to download.

## Confidentialité (en anglais, pour les relecteurs)

- **Single purpose:** Send the address of the current page, and optionally its site's cookies, to the Lasso desktop app running on the same computer, when the user clicks a button.
- **activeTab:** Read the address and title of the current tab when the user clicks the extension's icon.
- **cookies:** Read the cookies of the current page's site, only when the user leaves the box ticked and clicks a button, so the Lasso app can download a video that requires being signed in.
- **storage:** Remember the pairing with the Lasso app and the state of the cookies box.
- **Host permission `http://127.0.0.1/*`:** Talk to the Lasso app, which listens on the user's own computer.
- **Optional host permissions `*://*/*`:** Never requested as a whole. The extension asks for the current site only, when the user first sends its cookies.
- **Remote code:** No.
- **Données collectées à cocher :** « Authentication information » (cookies) et « Web history » (adresse de la page envoyée).
- **Règles de confidentialité :** https://github.com/Kronys256/lasso-video-downloader#privacy
