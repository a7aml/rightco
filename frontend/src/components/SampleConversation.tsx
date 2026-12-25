import { MessageBubble } from './MessageList'

/** An invented conversation for the main page. It plays once when the page opens. */
export function SampleConversation() {
  return (
    <figure className="sample">
      <figcaption>Sample conversation with a mock person</figcaption>
      <MessageBubble role="user">
        <p>I built an ordering app for bakeries. Now I need a technical co-founder.</p>
      </MessageBubble>
      <MessageBubble role="agent">
        <p>You built the whole app alone. How did the bakeries take it?</p>
      </MessageBubble>
      <MessageBubble role="user">
        <p>Twelve tried it. They like it, but nobody pays yet.</p>
      </MessageBubble>
      <MessageBubble role="agent">
        <p>Would a second developer have changed that, or someone who can sell?</p>
      </MessageBubble>
      <div className="sample-note">
        <h2>What I understand about you</h2>
        <p>
          <mark>Twelve bakeries tried your app, and none pay yet.</mark>
        </p>
      </div>
    </figure>
  )
}
