# Arkiston muunnos

Raakavienti säilyy omissa alkuperäisissä hakemistoissaan. Tyhjä juuren index.html on alkuperäinen vientitiedosto, ei julkaistun sivuston etusivu. Muunnin lukee UTF-8 HTML:n, poimii main-content-elementin, säilyttää tekijä- ja lisenssiluvut sekä järjestää navigaation alkuperäisten contents.html-tiedostojen mukaan.

## Inventaario ja testaus (4.12.2026)

- 36 opasta ja 688 oppaiden HTML-tiedostoa (36 sisällysluetteloa, 652 lukua); kaikki 688 tuotettu. Alkuperäisten oppaiden lisäksi juurella on tyhjä index.html.
- 3 177 kopioitua liitettä, mukana 36 PDF- ja 36 EPUB-tiedostoa. Vain tunnetut julkaistavat tiedostomuodot ja tunnistetut päätteettömät kuvat kopioidaan. PSD/EPS-lähteet ja muut tuntemattomat tiedostot jäävät raakavientiin.
- 831 ratkaisematta jäänyttä vanhaa tai paikallista linkkiviittausta (mukana toistuvia käyttäjäprofiililinkkejä); 434 ulkoisen kuvan viittausta, joita ei saatu paikallisiksi; 33 aktiivista tai metatietoelementtiä poistettu. Luvut ovat viittausten, eivät yksilöllisten kohteiden lukumääriä.
- Puuttuvat kuvat merkitään näkyvästi, historialliset linkit säilytetään mahdollisuuksien mukaan. Esimerkiksi Audacityn HTML-versio viittaa eri kuviin kuin sen EPUB; alkuperäisiä versioita ei yhdistetä arvaamalla.
- Automaattinen testi tarkistaa kaikkien verkkosivuston sisäisten tiedostolinkkien kohteet ja HTML-kattavuuden. Ulkoisia URL-osoitteita tai ankkureita ei ole kattavasti testattu.
- Kaikki HTML-lähteet luettiin UTF-8:na; selaintesti ei onnistunut paikallisen Chromium-asennuksen puuttuvan binäärin vuoksi.
- Raakavienti oli jo julkinen. HTML-tiedostot tarkistettiin ilmeisten avainten ja tunnuksia sisältävien URL-osoitteiden varalta; ei osumia. Löydetyt sähköpostit ovat tekijätietoja tai oppaiden esimerkkejä. Tarkistus ei ole kattava yksityisyys- tai lisenssiauditointi. Alkuperäiset lisenssitekstit ja krediitit säilytetään, eikä koko arkistolle oleteta yhtä lisenssiä.
- Tekstitys ja Videotekstitys ovat erillisiä alkuperäisiä vientihakemistoja. Molemmat säilytetään toistaiseksi, koska versioita ei ole vahvistettu identtisiksi.

## Rakentaminen

```sh
python -m pip install lxml
python scripts/build_archive.py
```

Sivusto syntyy `_site/`-hakemistoon; yksityiskohtaiset poikkeukset ja opasluettelo ovat `archive-report.json`-tiedostossa. Julkaisutyönkulku tallentaa raportin Actions-artefaktiksi.

GitHub Pagesin lähde: GitHub Actions. Sivukartta: https://tomitoivio.github.io/suomenkielinen-floss-manuals/sitemap.xml . Google Search Consolessa lisää URL-etuliite https://tomitoivio.github.io/suomenkielinen-floss-manuals/ , vahvista omistajuus ja lähetä sitemap.xml. Indeksointia ei taata.
