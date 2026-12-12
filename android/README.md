# Mímico Android (APK)

App Android nativo em Kotlin + Jetpack Compose para gravar e reproduzir toques
sem Termux, ADB ou computador.

## Requisitos

- **Android 14 (API 34) ou superior** para *gravar* toques.
- **Android 8 (API 26) ou superior** para abrir o app e reproduzir gravações.
- **Android Studio** (Ladybug ou mais novo), JDK 17 e Android SDK 35 para
  compilar.
- Gradle 8.9+ se for compilar por linha de comando.

> Este projeto ainda não foi compilado neste ambiente: a máquina não tem JDK,
> Android SDK nem Gradle instalados. O código precisa ser aberto no Android
> Studio e testado em um aparelho real.

## Como compilar

1. Abra a pasta `android/` no Android Studio.
2. Deixe o Gradle sincronizar (ele baixa AGP, Kotlin e Compose).
3. Conecte o celular com depuração USB ou use um emulador.
4. Rode o módulo `app` ou gere o APK:

```powershell
gradle assembleDebug
adb install -r app\build\outputs\apk\debug\app-debug.apk
```

Não há `gradle-wrapper.jar` versionado; use o Gradle do Android Studio ou um
Gradle instalado.

## Permissões

1. **Acessibilidade**: Configurações → Acessibilidade → Mímico OTP → ativar.
   É o que permite observar toques e injetar gestos.
2. **Sobreposição** (`SYSTEM_ALERT_WINDOW`): necessária para os controles
   flutuantes sobre o jogo.
3. **Notificações** (Android 13+): mostra o aviso do serviço flutuante.

## Uso

1. Abra o app e conceda as permissões.
2. Escolha o nome da gravação e toque em **Gravar** (ou abra os controles
   flutuantes e toque em **●**).
3. Interaja com o jogo normalmente.
4. Pare a gravação: ela é salva e aparece em **Gravações**.
5. Toque em **Reproduzir** na gravação desejada.

## Módulos

| Arquivo | Responsabilidade |
| --- | --- |
| `MainActivity.kt` | entrada Compose do app |
| `ui/MimicScreen.kt` | tela principal, permissões, gravações e controles |
| `ui/theme/Theme.kt` | tema Material 3 |
| `accessibility/MimicAccessibilityService.kt` | observa `onMotionEvent` e injeta gestos |
| `recording/TouchRecorder.kt` | converte `MotionEvent` em eventos físicos |
| `recording/GesturePlayer.kt` | reconstrói `GestureDescription` e reproduz |
| `recording/RecordingRepository.kt` | salva, lista, carrega e exclui JSON |
| `recording/RecordingModels.kt` | tipos de evento, gravação e resumo |
| `floating/FloatingControlsService.kt` | painel flutuante de gravar/parar/reproduzir |
| `MimicRuntime.kt` | estado compartilhado entre telas e serviços |
| `MimicApp.kt` | inicialização do repositório |

## Formato JSON

Os arquivos ficam em `context.filesDir/recordings`:

```json
{
  "name": "Gravação 01",
  "screen": { "width": 1080, "height": 2400 },
  "events": [
    { "type": "touch_down", "pointer": 0, "x": 500, "y": 800, "time": 0 },
    { "type": "move", "pointer": 0, "x": 520, "y": 900, "time": 35 },
    { "type": "touch_up", "pointer": 0, "x": 520, "y": 900, "time": 120 }
  ]
}
```

## Limitações reais

- A captura depende de `AccessibilityService.onMotionEvent`, disponível a
  partir do Android 14. O app não ativa o "modo de exploração por toque" para
  não alterar a forma como você joga.
- O Android pode limitar ou bloquear a entrega de eventos em alguns apps e
  aparelhos. Isso precisa ser validado no aparelho de destino.
- `GestureDescription` reproduz gestos agrupados; multitouch muito complexo
  pode não sair idêntico ao original.
- As coordenadas são da mesma tela/orientação em que a gravação foi feita.
- O uso da API de acessibilidade para automatizar outros apps pode violar os
  termos de uso de jogos e a política da Play Store. Este app é para uso
  pessoal/sideload, em ambientes onde automação é permitida.
- Se a captura não funcionar no seu aparelho, o caminho alternativo já
  implementado no repositório é o Mímico mobile via Termux + ADB
  (`python web_server.py --mobile-mimic`).
