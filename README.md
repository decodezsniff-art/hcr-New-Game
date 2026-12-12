# hcr-New-Game

Componentes HCR extraídos de `decodezsniff-art/New-Game2`.

## Contenido

- `bin/hcr`: script para activar o desactivar el servicio `hcr`.
- `bin/hcr-server`: servidor relay HCR empaquetado como binario.
- `sbin/HCRCustom`: submenú HCR personalizado en formato binario.
- `bin/hcr-ssh-menu`: lanzador Bash del menú userSSH propio.
- `bin/userSSH.py`: núcleo Python auditable para crear, eliminar y administrar usuarios, expiraciones, bloqueos, respaldos y sesiones SSH.
- `bin/hcr-ssh-menu.legacy`: copia del menú Bash anterior, conservada solo como referencia.

## Advertencia

Los binarios no incluyen código fuente y no han sido auditados completamente. El componente `hcr` puede crear un servicio systemd como `root`, escuchar en un puerto TCP y reenviar tráfico hacia un puerto SSH local. Revísalo en una máquina de prueba antes de usarlo en producción.

El controlador antiguo del repositorio admitía varios puertos, pero el instalador actual usa el instalador HCR adjunto y configura un solo servicio `hcr-server.service` por instalación.

```bash
sudo bash install.sh --port 8080 --transport plain --target 127.0.0.1:22
sudo bash install.sh --port 443 --transport tls --target 127.0.0.1:22 --tls-cert fullchain.pem --tls-key privkey.pem
sudo bash install.sh --uninstall
```

## Instalador

El instalador es autocontenido: si no encuentra `bin/hcr-server` o `bin/hcr-menu`, los descarga automáticamente desde este repositorio. Si se ejecuta sin `--port`, instala los componentes sin activar ningún puerto; los puertos se configuran después desde el menú.

```bash
sudo bash install.sh --help
```

Para instalar HCR en un puerto HTTP/SSH sin TLS:

```bash
sudo bash install.sh --port 80 --transport plain --target 127.0.0.1:22
```

Instalación rápida en una VPS nueva, equivalente a descargar y ejecutar un instalador remoto:

```bash
rm -f /root/install.sh; wget --no-cache -O /root/install.sh https://raw.githubusercontent.com/decodezsniff-art/hcr-New-Game/main/install.sh; chmod 755 /root/install.sh; /root/install.sh
```

Para crear manualmente otra instancia en un puerto diferente, usa un nombre de servicio distinto:

```bash
sudo bash install.sh --port 8080 --service-name hcr-server-8080 --transport plain --target 127.0.0.1:22
```

El instalador no modifica el firewall. Para desinstalar el servicio y conservar el binario y los certificados:

```bash
sudo bash install.sh --uninstall
```


## Menú interactivo

El instalador instala `bin/hcr-menu` en `/usr/local/bin/hcr-menu` y `bin/hcr-ssh-menu` en `/usr/local/bin/hcr-ssh-menu` cuando esos archivos están presentes. El menú es compatible con `hcr-server.service` y permite configurar un puerto, añadir otros puertos individualmente como `hcr-server-8080.service`, ajustar `--max-download-frame` y `--download-poll-timeout` para todos los puertos, incluso antes de crear el primero, eliminar un puerto específico sin afectar los demás, activar o desactivar High Performance (BBR + FQ), alternar el inicio y detención de los servicios, reiniciar, consultar registros y desinstalar completamente HCR. Las funciones de configurar puerto y transporte, cambiar el destino SSH, añadir y eliminar puertos están agrupadas en el submenú `Administrar puertos HCR`; el destino SSH se modifica desde su propia opción. La opción `Iniciar / detener HCR Server` inicia todos los servicios si están detenidos y los detiene si alguno está activo. Las funciones BBR + FQ están agrupadas en `Administrar High Performance (BBR + FQ)`, con un submenú visual de colores intensos para activar o desactivar el rendimiento. La desinstalación completa elimina los archivos HCR y revierte la configuración persistente de BBR + FQ, sin modificar el firewall. Los valores aparecen arriba con el formato `max-download-frame: 16384` y `download-poll-timeout: 8s`; los nuevos puertos los heredan automáticamente.

```bash
sudo hcr-menu
```

El gestor de usuarios y sesiones SSH ya no forma parte del menú principal HCR. Puedes ejecutarlo directamente:

```bash
sudo hcr-ssh-menu
```

El submenú nuevo combina Bash y Python. Crea usuarios locales con contraseña y shell `/usr/sbin/nologin`, administra expiración, lista cuentas registradas por userSSH, muestra información de cuenta y sesiones activas, cambia contraseñas, bloquea y desbloquea usuarios, elimina usuarios administrados y crea respaldos protegidos. El estado se guarda en `/etc/userSSH/users.json` y los respaldos en `/etc/userSSH/backups/`. No cambia `sshd_config`, no abre puertos, no instala servicios ocultos y no habilita acceso root. El menú anterior se conserva en `bin/hcr-ssh-menu.legacy` como referencia; no se instala ni se ejecuta.

También puedes consultar el servicio directamente:

```bash
sudo systemctl status hcr-server.service --no-pager
sudo journalctl -u hcr-server.service -n 50 --no-pager
```
