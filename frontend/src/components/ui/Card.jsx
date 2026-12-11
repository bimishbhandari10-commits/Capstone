import InterfaceIcon from '../layout/InterfaceIcon'

/**
 * Generic surface card. Optionally renders a titled header with an icon and
 * a trailing action slot, so it doubles as a dashboard panel.
 */
export default function Card({
  as: Tag = 'section',
  title,
  icon,
  action,
  className = '',
  children,
  ...rest
}) {
  const classes = ['ui-card', className].filter(Boolean).join(' ')
  const hasHeader = Boolean(title || action)

  return (
    <Tag className={classes} {...rest}>
      {hasHeader && (
        <div className="ui-card-head">
          <div className="ui-card-title">
            {icon && (
              <span className="ui-card-title-icon" aria-hidden="true">
                <InterfaceIcon className="interface-icon" name={icon} />
              </span>
            )}
            {title && <h3>{title}</h3>}
          </div>
          {action}
        </div>
      )}
      {children}
    </Tag>
  )
}
