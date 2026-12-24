# Mímico Android (APK)

App Android nativo em Kotlin + Jetpack Compose para gravar e reproduzir toques
sem Termux, ADB ou computador.

## Requisitos

- **Android 7 (API 24) ou superior** para abrir o app e reproduzir gravações.
- **Android 14 (API 34) ou superior** para gravar toques usando apenas a
  acessibilidade.
- Em Android antigo (7–13), a gravação usa **Shizuku** ou **root**:
  - **Shizuku**: instale o Shizuku, inicie o serviço e conceda a permissão ao
    Mímico. Em aparelhos sem depuração sem fio, o Shizuku precisa ser iniciado
    pelo PC via ADB depois de cada reinício (ou use root/Sui).
  - **Root**: com Magisk/KernelSU, autorize o `su` quando o app pedir.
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

### APK de release assinado

O build de debug usa a chave de debug e costuma ser mais sinalizado pelo Google
Play Protect. Para gerar um APK de release:

```powershell
keytool -genkeypair -v -keystore mimic-release.jks -alias mimic `
  -keyalg RSA -keysize 2048 -validity 10000
Copy-Item keystore.properties.example keystore.properties
# edite keystore.properties com as senhas e o alias usados acima
gradlew assembleRelease
```

O APK sai em `app/build/outputs/apk/release/app-release.apk`. Guarde o `.jks` e
as senhas: sem eles não é possível atualizar o app depois.

### Instalação sem desativar o Play Protect

O Play Protect alerta para APKs instalados fora da Play Store, principalmente
os que usam acessibilidade e sobreposição. Não é necessário desativá-lo:

- pelo gerenciador de arquivos, toque em **Mais detalhes → Instalar mesmo assim**
  quando essa opção aparecer;
- ou instale pelo ADB, que é um canal de desenvolvedor:

```powershell
adb install -r app\build\outputs\apk\release\app-release.apk
```

Instalar por ADB não desativa o Play Protect. Se o aparelho mostrar um alerta
mesmo assim, é porque ele foi projetado para desconfiar de apps fora da loja.

## Permissões

1. **Acessibilidade**: Configurações → Acessibilidade → Mímico OTP → ativar.
   É o que permite observar toques e injetar gestos.
   No Android 13+, um APK instalado fora da loja pode mostrar "Configuração
   restrita". O app exibe um tutorial com atalhos: tente ativar a acessibilidade
   uma vez, abra as informações do app, toque em **⋮ → Permitir configurações
   restritas** e ative de novo.
2. **Sobreposição** (`SYSTEM_ALERT_WINDOW`): necessária para os controles
   flutuantes sobre o jogo.
3. **Notificações** (Android 13+): mostra o aviso do serviço flutuante.

## Android antigo (antes do 14)

A partir do Android 14, o app usa `AccessibilityService.onMotionEvent` para
observar os toques sem alterar a forma como você joga.

Em versões anteriores essa API não existe. O app tenta então ler o touchscreen
pelo shell privilegiado (`getevent`) e reproduzir com `GestureDescription`:

1. Abra o app e veja a seção **Gravação em Android antigo**.
2. Toque em **Conceder Shizuku** (com o Shizuku já rodando) ou **Testar root**.
3. Quando o modo aparecer como **Shizuku** ou **root**, grave normalmente.

Sem Shizuku ou root não é possível gravar no aparelho; a interface de
acessibilidade sozinha não expõe os toques antes do Android 14.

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
| `recording/TouchRecorder.kt` | converte `MotionEvent` em eventos físicos (Android 14+) |
| `recording/ShellTouchRecorder.kt` | grava via `getevent` em Android antigo com Shizuku/root |
| `shell/ShellAccess.kt` | Shizuku, root e execução de comandos privilegiados |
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

- A captura direta por acessibilidade depende de
  `AccessibilityService.onMotionEvent`, disponível a partir do Android 14. O
  app não ativa o "modo de exploração por toque" para não alterar a forma como
  você joga.
- Em Android antigo, a gravação depende de Shizuku ou root; sem isso, só é
  possível abrir o app e reproduzir gravações que já estejam nele.
- O Android pode limitar ou bloquear a entrega de eventos em alguns apps e
  aparelhos. Isso precisa ser validado no aparelho de destino.
- `GestureDescription` reproduz gestos agrupados; multitouch muito complexo
  pode não sair idêntico ao original.
- As coordenadas são da mesma tela/orientação em que a gravação foi feita. Na
  gravação via shell (Android antigo), se o jogo roda em orientação diferente da
  natural do aparelho, os toques podem sair deslocados.
- O uso da API de acessibilidade para automatizar outros apps pode violar os
  termos de uso de jogos e a política da Play Store. Este app é para uso
  pessoal/sideload, em ambientes onde automação é permitida.
- Se a captura não funcionar no seu aparelho, o caminho alternativo já
  implementado no repositório é o Mímico mobile via Termux + ADB
  (`python web_server.py --mobile-mimic`).
