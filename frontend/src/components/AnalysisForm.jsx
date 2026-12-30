function AnalysisForm({
    question,
    setQuestion,
   analyzeStore,
    loading,
    error,
  }) {
    return (
      <div
        style={{
          background: "var(--sp-surface)",
          borderRadius: "22px",
          padding: "35px",
          boxShadow: "0 12px 35px rgba(0,0,0,.07)",
        }}
      >
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="مثال: حلل متجري بالكامل"
          style={{
            width: "100%",
            padding: "18px",
            fontSize: "18px",
            borderRadius: "12px",
            border: "1px solid #ddd",
            marginBottom: "20px",
            textAlign: "right",
          }}
        />
  
        <button
          onClick={analyzeStore}
          disabled={loading}
          style={{
            width: "100%",
            padding: "18px",
            borderRadius: "12px",
            border: "none",
            background: loading
              ? "#9dbac3"
              : "linear-gradient(90deg, var(--sp-primary-deep), var(--sp-primary))",
            color: "white",
            fontSize: "18px",
            cursor: loading ? "wait" : "pointer",
            transition: ".3s",
          }}
        >
          {loading ? "⏳ جاري تحليل المتجر..." : "🚀 تحليل المتجر"}
        </button>
  
        {error && (
          <p
            style={{
              color: "red",
              marginTop: "15px",
              textAlign: "center",
            }}
          >
            {error}
          </p>
        )}
      </div>
    );
  }
  
  export default AnalysisForm;
