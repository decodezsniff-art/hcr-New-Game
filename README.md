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

## Prueba de puertos

El script `tests/test-hcr-ports.py` comprueba cada puerto mediante TCP, una solicitud HTTP y un saludo SSH. No usa credenciales ni modifica el sistema:

```bash
python3 tests/test-hcr-ports.py --host 127.0.0.1 --ports 80,8080,8443
```

El código de salida es `0` si todos los puertos aceptan conexiones TCP y `1` si alguno no es accesible. Que HTTP o SSH aparezcan como `FAIL` puede ser normal si el puerto usa un protocolo de transporte distinto.
