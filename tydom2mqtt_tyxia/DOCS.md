# Tydom2MQTT — événements TYXIA et va-et-vient virtuel

**Version expérimentale : 3.5.3-tyxia.1**, dérivée de Tydom2MQTT 3.5.3.
Ce fork communautaire n'est pas une version officielle de Delta Dore ou de Tydom2MQTT.
Le code d'origine reste sous [licence MIT](../LICENSE).

## FR — Pourquoi ce correctif ?

Certaines commandes radio (notamment TYXIA 2600) sont visibles dans les journaux
Tydom2MQTT avec `Unknown device name` et `Unknown device type`, mais ne
produisent pas d'événement exploitable par Home Assistant. Voir le
[signalement amont #273](https://github.com/tydom2mqtt/tydom2mqtt/issues/273).
Une automatisation seule ne peut pas récupérer un message qui n'a jamais été
publié sur MQTT.

Le correctif transmet les actions radio transitoires avant le traitement des
types d'appareils habituel. Il ne modifie pas les commandes des volets, du
chauffage ou des éclairages existants et ne nécessite pas de créer une entité
MQTT Discovery pour le bouton. Les avertissements « Unknown device » peuvent
donc encore apparaître : ils ne signifient pas nécessairement que l'événement
MQTT a été perdu.

### Installation sur Home Assistant OS / Supervised

1. Sauvegarder la configuration et le module Tydom2MQTT existant. Noter ses
   paramètres et ses options de démarrage automatique / watchdog. Ne pas
   désinstaller l'ancien module.
2. Dans Paramètres > Applications (ou Modules complémentaires) > Boutique >
   menu ⋮ > Dépôts, ajouter **exactement** l'URL suivante :

   `https://github.com/juldegw/tydom2mqtt#fix/tyxia-3.5.3`

3. Installer **Tydom2MQTT - TYXIA local**. Le module est construit à partir
   de l'image amont 3.5.3 et exécute des tests automatisés pendant la construction.
   Une connexion Internet est nécessaire pour récupérer le dépôt et l'image.
4. Recopier les paramètres nécessaires depuis le module existant, localement
   dans l'interface : adresse IP Tydom, MAC, mot de passe de la passerelle,
   paramètres MQTT et autres options utiles. Pour un fonctionnement local,
   utiliser l'adresse IP et les identifiants locaux valides ; ne pas supposer
   qu'une authentification cloud fonctionne sans Internet. Ne jamais copier
   ces secrets dans GitHub, une capture d'écran ou un rapport public.
5. Arrêter le module d'origine et désactiver son démarrage automatique et son
   watchdog. **Ne pas faire fonctionner les deux ponts simultanément.**
6. Démarrer le module personnalisé. Vérifier les connexions MQTT et Tydom,
   puis les états des appareils et les commandes habituelles. Si tout fonctionne,
   activer son démarrage automatique et son watchdog. Garder les mises à jour
   automatiques désactivées tant que la compatibilité n'est pas confirmée.
   Adapter, si nécessaire, les automatismes de surveillance qui redémarrent
   explicitement l'ancien module par son slug.

Le pont reste utilisable localement une fois installé, avec une passerelle
joignable en LAN, des identifiants locaux valides et un broker MQTT local.

### Identifier les boutons

Dans Home Assistant, ouvrir l'intégration MQTT puis « Écouter un sujet »
(ou utiliser un client MQTT local autorisé). Écouter :

```text
tydom/+/endpoints/+/data/action
```

Actionner un seul bouton à la fois. Relever les identifiants de périphérique
et d'endpoint dans le sujet, sans les rendre publics si ce n'est pas nécessaire.
Exemple **fictif**, à remplacer :

```text
tydom/123456789/endpoints/123456789/data/action
```

Appui court :
```json
{"name":"action","value":"TOGGLE","event_type":"press_end"}
```

Appui long, lorsque la passerelle émet une action terminée par `_LONG` :
```json
{"name":"action","value":"TOGGLE_LONG","event_type":"long_press_end"}
```

L'événement est publié en QoS 0, sans rétention. Les valeurs vides et
`IDLE`, les données non valides et les réponses HTTP de polling ne sont pas
rejouées. Le correctif ne déduit pas la durée d'appui si le produit ne fournit
pas d'action longue. Une perte de message MQTT reste possible en QoS 0.

### Exemple : deux commandes, une lumière ou un groupe de spots

Dans Home Assistant, créer une automatisation (édition YAML) en adaptant les
deux sujets MQTT et l'entité cible. Le second sujet ci-dessous est fictif lui
aussi. Une file commune et une commande basée sur l'état réel du groupe
évitent que chaque interrupteur conserve un état ON/OFF indépendant. L'attente
de confirmation est bornée à deux secondes.

```yaml
alias: Va-et-vient virtuel TYXIA
description: Deux boutons commandent le même groupe de lumières.
triggers:
  - trigger: mqtt
    topic: tydom/123456789/endpoints/123456789/data/action
    value_template: "{{ value_json.event_type | default('') }}"
    payload: press_end
  - trigger: mqtt
    topic: tydom/987654321/endpoints/987654321/data/action
    value_template: "{{ value_json.event_type | default('') }}"
    payload: press_end
actions:
  - choose:
      - conditions:
          - condition: state
            entity_id: light.groupe_spots
            state: "on"
        sequence:
          - action: light.turn_off
            target:
              entity_id: light.groupe_spots
          - wait_template: "{{ is_state('light.groupe_spots', 'off') }}"
            timeout: "00:00:02"
            continue_on_timeout: true
      - conditions:
          - condition: state
            entity_id: light.groupe_spots
            state: "off"
        sequence:
          - action: light.turn_on
            target:
              entity_id: light.groupe_spots
          - wait_template: "{{ is_state('light.groupe_spots', 'on') }}"
            timeout: "00:00:02"
            continue_on_timeout: true
mode: queued
max: 10
```

Désactiver les anciens automatismes qui traitent les mêmes boutons, pour
éviter les doubles commandes. Pour intégrer une variation de luminosité,
ajouter un déclencheur avec `payload: long_press_end` et un identifiant
distinct, puis une branche d'action dédiée dans la même file. Par exemple,
une variation de 20 points avec inversion du sens nécessite un helper
`input_boolean` mémorisant le sens et des bornes adaptées à la lumière.
Ne pas inclure les rubans LED dans le groupe si l'on souhaite les laisser
indépendants.

### Vérification et limites

- Tests automatisés : appui court, appui long simulé, exclusion de IDLE,
  d'une validité incorrecte et d'une réponse HTTP de polling. Le build
  échoue si un de ces tests échoue.
- Validation sur une installation réelle : Home Assistant OS x86-64,
  Tydom2MQTT 3.5.3, MQTT local, deux interrupteurs, dont un TYXIA 2600.
  Les appuis courts et le va-et-vient ont été confirmés par l'utilisateur.
  Les sept têtes thermostatiques ont de nouveau transmis leurs états après
  la bascule de module. L'appui long est couvert par le test simulé ;
  sa validation physique n'est pas documentée séparément.
- Les autres matériels et architectures ne sont pas tous validés. Ce correctif
  générique ne constitue pas une prise en charge complète de toute la gamme
  TYXIA (découverte, pile, association, etc.). Les deux avertissements amont
  peuvent subsister.
- Contrôler que chaque basculement physique génère un événement. En cas
  d'absence de signal, ne pas inventer une seconde action à partir de IDLE ;
  vérifier d'abord le sujet et le comportement de la passerelle.
- Vérifier le contrôle depuis chaque bouton dans les deux sens, depuis
  l'interface, le comportement au redémarrage, la variation si disponible
  et les automatismes de chauffage / autres équipements.

### Retour arrière

Arrêter le module personnalisé ; désactiver son démarrage automatique et
son watchdog. Redémarrer le module d'origine, rétablir ses options de
démarrage, ses automatismes de surveillance et les anciens déclencheurs
conservés dans la sauvegarde. Vérifier que les appareils communiquent.
Aucune suppression des associations radio n'est nécessaire.

### Confidentialité

Les sujets et identifiants d'exemple sont fictifs. Ne publier ni mot de passe,
ni MAC réelle, ni adresse IP de son installation, ni logs bruts. Le mode
DEBUG de la version amont peut afficher des paramètres sensibles : privilégier
INFO, et expurger les extraits avant de les partager.

## EN — Quick start

This unofficial fork forwards transient radio actions ignored by upstream
Tydom2MQTT 3.5.3 to MQTT. Add
`https://github.com/juldegw/tydom2mqtt#fix/tyxia-3.5.3`
to the Home Assistant app/add-on store, install **Tydom2MQTT - TYXIA local**,
copy your existing local gateway and MQTT configuration privately, then
stop the original bridge before starting the new one. Keep the original
installed for rollback; do not run both simultaneously. Check existing
devices and reconnect/watchdog automations before enabling automatic startup.

Subscribe to `tydom/+/endpoints/+/data/action` and press one button at a time.
The message is a JSON object with `name`, `value` and `event_type`.
Use `press_end` for toggling and `long_press_end` for long-press actions
when the gateway supplies a `_LONG` value. Messages use QoS 0 and are not
retained. The shared queued YAML automation above illustrates a virtual
two-way switch; replace both fictional IDs and the light entity.

Build-time tests cover short/long actions and exclusion of idle, invalid
and polling responses. Short presses and two-way switching were confirmed
in a real x86-64 HAOS installation; physical long-press validation is not
separately recorded. Other models/architectures are not guaranteed. This is
not full TYXIA discovery support. Never publish credentials or raw debug logs.

Rollback: stop the fork, disable its boot/watchdog, restart the original
add-on and restore its startup settings and automation references.

## Sources et contributions

- [Projet Tydom2MQTT d'origine](https://github.com/tydom2mqtt/tydom2mqtt)
- [Version 3.5.3 de référence](https://github.com/tydom2mqtt/tydom2mqtt/tree/3.5.3)
- [Dépôt original de modules complémentaires](https://github.com/fmartinou/hassio-addons)
- [Signalement TYXIA 2600 / 4600](https://github.com/tydom2mqtt/tydom2mqtt/issues/273)
- [Intégration Delta Dore Tydom de CyrilP](https://github.com/CyrilP/hass-deltadore-tydom-component),
  référence pour la convention `press_end` / `long_press_end`.

Les retours de test anonymisés sont bienvenus via les issues du fork si
elles sont activées. Indiquer modèle, version, architecture et résultat,
sans identifiants réels ni secrets.
