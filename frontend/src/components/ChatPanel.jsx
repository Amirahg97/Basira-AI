import { useEffect, useRef } from "react";
import {
  Bot,
  Send,
  Sparkles,
  ShoppingCart,
  TrendingUp,
  PackageSearch,
} from "lucide-react";
import "./ChatPanel.css";
import { BRAND_NAME } from "../branding";

function ChatPanel({
  messages,
  question,
  setQuestion,
  analyzeStore,
  loading,
  error,
}) {
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, loading]);

  const handleSubmit = () => {
    if (!question.trim() || loading) {
      return;
    }

    analyzeStore();
  };

  const handleKeyDown = (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      handleSubmit();
    }
  };

  const suggestedQuestions = [
    {
      icon: TrendingUp,
      text: "ما ملخص المبيعات؟",
    },
    {
      icon: ShoppingCart,
      text: "هل توجد طلبات متأخرة؟",
    },
    {
      icon: PackageSearch,
      text: "ما حالة المخزون؟",
    },
  ];

  const selectSuggestedQuestion = (text) => {
    setQuestion(text);
  };

  return (
    <section className="chat-panel" dir="rtl">
      <header className="chat-panel__header">
        <div className="chat-panel__identity">
          <div className="chat-panel__logo">
            <Bot size={24} strokeWidth={2.2} />
          </div>

          <div>
            <div className="chat-panel__title-row">
              <h2 className="chat-panel__title">
                {"مساعد " + BRAND_NAME}
              </h2>

              <span className="chat-panel__status">
                <span className="chat-panel__status-dot" />
                متصل
              </span>
            </div>

            <p className="chat-panel__subtitle">
              اسألي عن المبيعات، الطلبات، العملاء أو المخزون.
            </p>
          </div>
        </div>

        <div className="chat-panel__ai-badge">
          <Sparkles size={16} />
          مدعوم بالذكاء الاصطناعي
        </div>
      </header>

      <div className="chat-panel__messages">
        {messages.length === 0 ? (
          <div className="chat-panel__empty">
            <div className="chat-panel__empty-icon">
              <Sparkles size={30} strokeWidth={1.9} />
            </div>

            <h3>كيف أقدر أساعدك اليوم؟</h3>

            <p>
              اكتبي سؤالك، وسأحلل بيانات متجرك وأعرض لك أهم النتائج
              والتوصيات.
            </p>

            <div className="chat-panel__suggestions">
              {suggestedQuestions.map((item) => {
                const Icon = item.icon;

                return (
                  <button
                    key={item.text}
                    type="button"
                    className="chat-panel__suggestion"
                    onClick={() => selectSuggestedQuestion(item.text)}
                    disabled={loading}
                  >
                    <Icon size={18} />
                    <span>{item.text}</span>
                  </button>
                );
              })}
            </div>
          </div>
        ) : (
          messages.map((message, index) => {
            const isUser = message.role === "user";

            return (
              <div
                key={`${message.role}-${index}`}
                className={`chat-panel__message-row ${
                  isUser
                    ? "chat-panel__message-row--user"
                    : "chat-panel__message-row--assistant"
                }`}
              >
                {!isUser && (
                  <div className="chat-panel__avatar">
                    <Bot size={19} />
                  </div>
                )}

                <div
                  className={`chat-panel__message ${
                    isUser
                      ? "chat-panel__message--user"
                      : "chat-panel__message--assistant"
                  }`}
                >
                  {!isUser && (
                    <div className="chat-panel__message-label">
                      {BRAND_NAME}
                    </div>
                  )}

                  <div className="chat-panel__message-text">
                    {message.text}
                  </div>
                </div>
              </div>
            );
          })
        )}

        {loading && (
          <div className="chat-panel__message-row chat-panel__message-row--assistant">
            <div className="chat-panel__avatar">
              <Bot size={19} />
            </div>

            <div className="chat-panel__message chat-panel__message--assistant chat-panel__thinking">
              <span className="chat-panel__thinking-text">
                جاري تحليل بيانات المتجر
              </span>

              <span className="chat-panel__typing-dots">
                <span />
                <span />
                <span />
              </span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <div className="chat-panel__composer">
        <textarea
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="اكتبي سؤالك عن متجرك هنا..."
          className="chat-panel__input"
          rows={1}
          disabled={loading}
          aria-label="سؤال المستخدم"
        />

        <button
          type="button"
          onClick={handleSubmit}
          disabled={loading || !question.trim()}
          className="chat-panel__send-button"
          aria-label="إرسال السؤال"
        >
          {loading ? (
            <span className="chat-panel__button-loader" />
          ) : (
            <>
              <span>إرسال</span>
              <Send size={18} />
            </>
          )}
        </button>
      </div>

      <div className="chat-panel__footer">
        اضغطي Enter للإرسال وShift + Enter لسطر جديد.
      </div>

      {error && (
        <div className="chat-panel__error" role="alert">
          {error}
        </div>
      )}
    </section>
  );
}

export default ChatPanel;
