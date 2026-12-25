/** Shared by every page, so it can move from one to the next. */
export function Headline({ as: Tag = 'h1' }: { as?: 'h1' | 'p' }) {
  return (
    <Tag className="headline">
      Find the <span className="nowrap">co-founder</span> you actually need.
    </Tag>
  )
}
