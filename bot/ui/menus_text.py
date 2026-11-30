USER_MAIN_MENU = """<b>🛡 ANON OSINT NEXUS | Proxy & Security SaaS</b>
Bienvenido, <b>{name}</b>.
<b>📊 Estado de Cuenta:</b>
├ <b>Plan:</b> {plan_badge}
├ <b>Cuota Hoy:</b> {used}/{total}
└ <b>Progreso:</b> [{bar}]
Selecciona una opción en el menú inferior:"""

SELECT_PROTOCOL = "<b>🌐 Selector de Protocolo</b>\nTu plan (<b>{plan}</b>) determina si puedes usar SOCKS5."
SELECT_QUALITY = "<b>⚡ Selector de Calidad</b>\nSelecciona la calidad/latencia deseada.\n<i>Fast: &lt; {max_lat}ms</i>"

PROFILE_TEXT = """<b>👤 Tu Perfil</b>
├ <b>ID:</b> <code>{user_id}</code>
├ <b>Rol:</b> {role}
├ <b>Idioma:</b> {lang}
└ <b>Zona Horaria:</b> {tz}
<b>💳 Suscripción</b>
├ <b>Plan Actual:</b> {plan_badge}
├ <b>Expira:</b> {expire}
└ <b>Latencia Max:</b> {max_lat}ms"""

APP_SCAN_START = "<b>🦠 Escáner de Seguridad</b>\nEnvía un archivo (APK, EXE, ZIP) hasta {max_mb}MB o envía un hash SHA-256."
MEDIA_DL_START = "<b>📥 Descarga Multimedia Universal</b>\nEnvía la URL.\n<i>Límite: {max_mb}MB o {max_sec} segundos.</i>"
CHECK_START = "<b>🔍 Comprobador de Proxies</b>\nEnvía una lista de proxies en texto o archivo .txt para verificarlos."
DORKS_START = "<b>🕸 Generador de Dorks (Beta)</b>\nEnvía la palabra clave a buscar."
BILLING_TEXT = "<b>💳 Pagos y Planes</b>\nNuestros planes se pagan vía Cripto (USDT). Manda tu pago y avisa a soporte, o canjea un código si ya lo tienes."

ADMIN_USERINFO = """<b>🕵️ Dossier de Usuario</b>\nTarget: <code>{uid}</code>\nPlan: {plan} (Expira: {expire})\nCuota: {used}/{total}\nLeases Activos: {leases}\nBanned: {banned}\nAcciones abajo:"""
