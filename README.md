# hcr-New-Game

Componentes HCR extraídos de `decodezsniff-art/New-Game2`.

## Contenido

- `bin/hcr`: script para activar o desactivar el servicio `hcr`.
- `bin/hcr-server`: servidor relay HCR empaquetado como binario.
- `sbin/HCRCustom`: submenú HCR personalizado en formato binario.

## Advertencia

Los binarios no incluyen código fuente y no han sido auditados completamente. El componente `hcr` puede crear un servicio systemd como `root`, escuchar en un puerto TCP y reenviar tráfico hacia un puerto SSH local. Revísalo en una máquina de prueba antes de usarlo en producción.

El script admite varios puertos en una sola orden. Crea una unidad systemd independiente por cada puerto. Ejemplos:

```bash
hcr --on
hcr --on --port 80,8080,8443 --ssh 22
hcr --off
```

## Instalador

El instalador se puede ejecutar sin activar ningún puerto:

```bash
curl -fsSL https://raw.githubusercontent.com/decodezsniff-art/hcr-New-Game/main/install.sh -o /tmp/hcr-install.sh
sudo bash /tmp/hcr-install.sh
```

Para instalar y activar varios puertos hacia SSH 22:

```bash
sudo bash /tmp/hcr-install.sh --ports 80,8080,8443 --ssh-port 22
```

El instalador no modifica el firewall. Para desinstalar los componentes que instaló:

```bash
sudo bash /tmp/hcr-install.sh --uninstall
```


## Menú interactivo

El instalador incluye `hcr-menu`, un menú Bash con la paleta de colores del menú original. Permite configurar varios puertos, consultar estados, reiniciar servicios, revisar logs, detenerlos y desinstalar HCR. En la parte superior del menú principal, los puertos HCR activos aparecen con un formato sencillo, por ejemplo `Puerto 80 activo`:

```bash
sudo hcr-menu
```
