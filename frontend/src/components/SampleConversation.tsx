import { MessageBubble } from './MessageList'

/** An invented conversation for the main page. It plays once when the page opens. */
export function SampleConversation() {
  return (
    <figure className="sample">
      <figcaption>Sample conversation with an invented person</figcaption>
      <MessageBubble role="user">
        <p>I built a stock app for small cafes. I think I need a second developer.</p>
      </MessageBubble>
      <MessageBubble role="agent">
        <p>You built the whole app alone. How did the cafes take it?</p>
      </MessageBubble>
      <MessageBubble role="user">
        <p>14 cafes tested it. Nobody pays yet.</p>
      </MessageBubble>
      <MessageBubble role="agent">
        <p>Would a second developer have changed that, or someone who can sell?</p>
      </MessageBubble>
      <div className="sample-note">
        <h2>What you really need</h2>
        <p>
          <mark>Someone who can sell, so you can keep building.</mark>
        </p>
      </div>
    </figure>
  )
}
