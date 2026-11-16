# Addhole (for dnsmasq)
  - Package: [master/make/pkgs/addhole/](https://github.com/Freetz-NG/freetz-ng/tree/master/make/pkgs/addhole/)
  - Steward: [@fda77](https://github.com/fda77)

Addhole ist eine Erweiterung für Dnsmasq.<br>

[![screenshot](../screenshots/000-PKG_addhole_md.png)](../screenshots/000-PKG_addhole.png)

 - Mit Addhole können Listen mit Hostnamen in Dnsmasq eingebunden werdend die blockiert werden. Es gibt Listen mit Hosts die Werbung, Malware, Viren etc verbreiten.
   Listen im Hosts-Format und Listen mit einer Domain pro Zeile (auch "Wildcard Domains" mit `*.`) werden unterstützt, jede Domain wird samt ihrer Subdomains blockiert.
   Ausnahmen geben eine Domain samt ihrer Subdomains wieder frei.
   Das Package ist vergleichbar mit Pi-Hole, nur ohne Webinterface mit den Zugriffsstatistiken und ohne ein zusätzliches Gerät.

 - Die Option "Preset ad filter (7530 guide)" unter "Dnsmasq" in `make menuconfig` stellt Dnsmasq, Addhole und crond im Image so ein wie die Anleitung zum Werbefilter auf der 7530 in [docs/prerequisites](../prerequisites/README.md), mit HaGeZi Multi PRO als Liste.
   Das sind nur Voreinstellungen, auf der Box gespeicherte Einstellungen gelten weiter und alles bleibt im Webinterface änderbar.

 - Dnsmasq benötigt für die Listen zusätzlichen Ram, etwa 5 MB je 100000 blockierte Domains.
   Gemessen in einer Simulation der FRITZ!Box 7530: etwa 9,5 MB mit HaGeZi Multi PRO (etwa 211000 Domains).
   Dazu kommt die Liste, die Addhole für Dnsmasq im Ram erzeugt, etwa 3 MB je 100000 Domains.
   Hinweis: Dies macht keinen Sinn auf einer Fritzbox mit 32 MB Ram!
   Die Listen können automatisch mit Cron aktualisert werden. Es könne zusätzlich eigene Hosts angegeben werden

 - Vorsicht: Die Namensauflösung wird auf dem Server (Dnsmasq), dem Client (Linux, Windows, Android, ...) und im Anwendungsprogramm (zb Webbrowser) gecacht!
   Falls sich nicht sofort eine Änderung zeigt, alle Caches löschen - oder einfach alles rebooten...

