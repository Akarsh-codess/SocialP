import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import App from "@/App";

describe("SocialP public landing, navigation, and auth UI", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 401,
        json: async () => ({
          success: false,
          error: { code: "UNAUTHORIZED", message: "Authentication required." },
        }),
      }),
    );
  });

  it("renders public navigation links and hero copy", async () => {
    window.history.pushState({}, "", "/");
    render(<App />);
    expect(await screen.findByText(/One integrated OS for/i)).toBeInTheDocument();
    expect(screen.getAllByRole("link", { name: /^Features$/i }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole("link", { name: /^For Creators$/i }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole("link", { name: /^For Businesses$/i }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole("link", { name: /^Marketplace$/i }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole("link", { name: /^Pricing$/i }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole("link", { name: /^Community$/i }).length).toBeGreaterThan(0);
    expect(await screen.findByRole("link", { name: /^Login$/i })).toBeInTheDocument();
    expect(await screen.findByRole("link", { name: /^Sign Up$/i })).toBeInTheDocument();
  });

  it("supports switching between email and mobile registration channels", async () => {
    window.history.pushState({}, "", "/signup");
    render(<App />);
    expect(await screen.findByLabelText(/Email address/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Mobile Number/i }));
    expect(screen.getByLabelText(/Mobile number/i)).toBeInTheDocument();
  });

  it("renders login form and forgot password link", async () => {
    window.history.pushState({}, "", "/login");
    render(<App />);
    expect(await screen.findByLabelText(/Email or mobile number/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Password/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Forgot password\?/i })).toBeInTheDocument();
  });
});
