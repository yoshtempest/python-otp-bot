/** Ícones em SVG, sem dependências externas. */

const base = {
  viewBox: '0 0 24 24',
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 1.8,
  strokeLinecap: 'round',
  strokeLinejoin: 'round',
  'aria-hidden': true,
}

function Icon({ children, size = 18, className, ...rest }) {
  return (
    <svg
      {...base}
      width={size}
      height={size}
      className={className}
      {...rest}
    >
      {children}
    </svg>
  )
}

export const PlayIcon = (props) => (
  <Icon {...props}>
    <path d="M8 5.5v13l10-6.5-10-6.5Z" />
  </Icon>
)

export const StopIcon = (props) => (
  <Icon {...props}>
    <rect x="6" y="6" width="12" height="12" rx="2.5" />
  </Icon>
)

export const PauseIcon = (props) => (
  <Icon {...props}>
    <path d="M9 5v14M15 5v14" />
  </Icon>
)

export const PlusIcon = (props) => (
  <Icon {...props}>
    <path d="M12 5v14M5 12h14" />
  </Icon>
)

export const TrashIcon = (props) => (
  <Icon {...props}>
    <path d="M4 7h16M9 7V5h6v2M7 7l1 13h8l1-13M10 11v5M14 11v5" />
  </Icon>
)

export const CloseIcon = (props) => (
  <Icon {...props}>
    <path d="m6 6 12 12M18 6 6 18" />
  </Icon>
)

export const RefreshIcon = (props) => (
  <Icon {...props}>
    <path d="M20 11a8 8 0 1 0-2.3 5.7M20 5v6h-6" />
  </Icon>
)

export const DownloadIcon = (props) => (
  <Icon {...props}>
    <path d="M12 4v11m0 0 4-4m-4 4-4-4M5 19h14" />
  </Icon>
)

export const KeyboardIcon = (props) => (
  <Icon {...props}>
    <rect x="3" y="6" width="18" height="12" rx="2.5" />
    <path d="M7 10h.01M11 10h.01M15 10h.01M8 14h8" />
  </Icon>
)

export const MouseIcon = (props) => (
  <Icon {...props}>
    <rect x="7" y="3" width="10" height="18" rx="5" />
    <path d="M12 7v4" />
  </Icon>
)

export const BoxIcon = (props) => (
  <Icon {...props}>
    <path d="m12 3 8 4.5v9L12 21l-8-4.5v-9L12 3Z" />
    <path d="m4 7.5 8 4.5 8-4.5M12 12v9" />
  </Icon>
)

export const SkullIcon = (props) => (
  <Icon {...props}>
    <path d="M12 3a7 7 0 0 0-7 7c0 2.4 1.2 4 2.5 5.2V19h9v-3.8C17.8 14 19 12.4 19 10a7 7 0 0 0-7-7Z" />
    <path d="M9 9h.01M15 9h.01M10 19v2M14 19v2" />
  </Icon>
)

export const CrosshairIcon = (props) => (
  <Icon {...props}>
    <circle cx="12" cy="12" r="7" />
    <path d="M12 2v4M12 18v4M2 12h4M18 12h4" />
  </Icon>
)

export const CheckIcon = (props) => (
  <Icon {...props}>
    <path d="m5 12.5 4.5 4.5L19 7" />
  </Icon>
)

export const AlertIcon = (props) => (
  <Icon {...props}>
    <path d="M12 4 3 20h18L12 4Z" />
    <path d="M12 10v4M12 17h.01" />
  </Icon>
)

export const TerminalIcon = (props) => (
  <Icon {...props}>
    <path d="m5 7 4 5-4 5M12 17h7" />
  </Icon>
)

export const SlidersIcon = (props) => (
  <Icon {...props}>
    <path d="M4 7h10M18 7h2M4 17h2M10 17h10" />
    <circle cx="16" cy="7" r="2" />
    <circle cx="8" cy="17" r="2" />
  </Icon>
)

export const BoltIcon = (props) => (
  <Icon {...props}>
    <path d="M13 2 4 14h6l-1 8 9-12h-6l1-8Z" />
  </Icon>
)

export const ChevronRightIcon = (props) => (
  <Icon {...props}>
    <path d="m9 5 7 7-7 7" />
  </Icon>
)
