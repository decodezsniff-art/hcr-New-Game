# hcr-New-Game

Componentes HCR extraídos de `decodezsniff-art/New-Game2`.

## Contenido

- `bin/hcr`: script para activar o desactivar el servicio `hcr`.
- `bin/hcr-server`: servidor relay HCR empaquetado como binario.
- `sbin/HCRCustom`: submenú HCR personalizado en formato binario.
- `bin/hcr-ssh-menu`: menú Bash para crear, eliminar y administrar usuarios, expiraciones, conexiones y sesiones SSH.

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

El instalador instala `bin/hcr-menu` en `/usr/local/bin/hcr-menu` y `bin/hcr-ssh-menu` en `/usr/local/bin/hcr-ssh-menu` cuando esos archivos están presentes. El menú es compatible con `hcr-server.service` y permite configurar un puerto, añadir otros puertos individualmente como `hcr-server-8080.service`, ajustar `--max-download-frame` y `--download-poll-timeout` para todos los puertos, incluso antes de crear el primero, eliminar un puerto específico sin afectar los demás, activar o desactivar High Performance (BBR + FQ), iniciar, detener, reiniciar, consultar registros y desinstalar completamente HCR. La desinstalación completa elimina los archivos HCR y revierte la configuración persistente de BBR + FQ, sin modificar el firewall. Los valores aparecen arriba con el formato `max-download-frame: 16384` y `download-poll-timeout: 8s`; los nuevos puertos los heredan automáticamente.

```bash
sudo hcr-menu
```

En el menú HCR, selecciona la opción `14) Administrar usuarios y sesiones SSH`. También puedes ejecutarlo directamente:

```bash
sudo hcr-ssh-menu
```

El submenú crea usuarios locales con contraseña, duración configurable y límite de conexiones simultáneas, elimina usuarios normales con confirmación, lista cuentas con estado, expiración y conexiones, cambia contraseñas, cambia la duración, cambia el límite de conexiones, bloquea y desbloquea usuarios, y muestra las sesiones y conexiones SSH activas. Al crear o renovar una cuenta, la duración predeterminada es de 30 días; usa `0` para dejarla sin vencimiento. El límite predeterminado es de 1 conexión; usa `0` para dejarlo sin límite. El límite se guarda en `/etc/security/limits.d/` y requiere que PAM tenga activo `pam_limits`. No cambia `sshd_config`, no abre puertos y no habilita acceso root.

También puedes consultar el servicio directamente:

```bash
sudo systemctl status hcr-server.service --no-pager
sudo journalctl -u hcr-server.service -n 50 --no-pager
```
