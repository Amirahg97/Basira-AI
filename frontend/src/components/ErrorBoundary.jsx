import { Component } from "react";

import { BRAND_NAME } from "../branding";

class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error, info) {
    console.error("تعذر عرض نتيجة " + BRAND_NAME, error, info);
  }

  componentDidUpdate(previousProps) {
    if (
      this.state.hasError &&
      previousProps.resetKey !== this.props.resetKey
    ) {
      this.setState({ hasError: false });
    }
  }

  render() {
    if (this.state.hasError) {
      return (
        <div
          role="alert"
          dir="rtl"
          style={{
            marginTop: "28px",
            padding: "18px",
            borderRadius: "15px",
            background: "#fff7f6",
            border: "1px solid #fecdca",
            color: "#b42318",
            textAlign: "right",
          }}
        >
          حدث خطأ أثناء عرض النتيجة. يرجى المحاولة مرة أخرى.
        </div>
      );
    }

    return this.props.children;
  }
}

export default ErrorBoundary;
