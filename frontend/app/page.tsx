"use client";
import { inspectRestaurantDescription } from "../lib/content-safety";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { useEffect, useState } from "react";

import {
  createEvaluationToken,
  sendChatMessage,
  getRestaurantMenu,
  addToCart,
  getCart,
  previewOrder,
  placeOrder,
  trackOrder,
  cancelOrder,
  type OrderTracking,
  type Restaurant,
  type RestaurantMenu,
  type MenuDish,
  type CartResponse,
  type OrderPreview,
  type PlacedOrder,
} from "../lib/api";

type Message = {
  role: "assistant" | "user";
  content: string;
  toolCalls?: string[];
};

type Diet = "veg" | "jain" | "eggetarian" | "nonveg";
function isRestaurant(value: unknown): value is Restaurant {
  if (!value || typeof value !== "object") return false;

  const item = value as Record<string, unknown>;

  return (
    typeof item.id === "string" &&
    typeof item.name === "string" &&
    typeof item.city === "string" &&
    typeof item.cuisine === "string" &&
    typeof item.description === "string" &&
    item.description.length <= 2000 &&
    typeof item.rating === "number" &&
    Number.isFinite(item.rating) &&
    typeof item.is_open === "boolean" &&
    typeof item.price_band === "number"
  );
}
export default function Home() {
  // Chat
  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      content:
        "Hello! Welcome to Twiggy Genie!\n\nCreate your food profile and discover delicious restaurants!",
    },
  ]);

  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [tracking, setTracking] = useState<OrderTracking | null>(null);
  const [trackingLoading, setTrackingLoading] = useState(false);
  const [trackingError, setTrackingError] = useState("");
  const [cancellingOrder, setCancellingOrder] = useState(false);
  // User profile
  const [diet, setDiet] = useState<Diet>("veg");
  const [city, setCity] = useState("Bengaluru");
  const [budget, setBudget] = useState("500");
  const [allergens, setAllergens] = useState<string[]>([]);

  const [token, setToken] = useState("");
  const [agentSessionId, setAgentSessionId] = useState<string | null>(null);
  const [profileLoading, setProfileLoading] = useState(false);
  const [profileMessage, setProfileMessage] = useState("");

  // Restaurants and menu
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [menu, setMenu] = useState<RestaurantMenu | null>(null);
  const [selectedRestaurantId, setSelectedRestaurantId] = useState<string | null>(null);

  const [menuLoading, setMenuLoading] = useState(false);
  const [menuError, setMenuError] = useState("");

  // Cart
  const [cart, setCart] = useState<CartResponse | null>(null);
  const [cartLoading, setCartLoading] = useState(false);
  const [addingDish, setAddingDish] = useState<string | null>(null);

  // Orders
  const [orderPreview, setOrderPreview] =
    useState<OrderPreview | null>(null);

  const [orderLoading, setOrderLoading] = useState(false);
  const [orderError, setOrderError] = useState("");
  const [placingOrder, setPlacingOrder] = useState(false);
  const [placedOrder, setPlacedOrder] =
    useState<PlacedOrder | null>(null);
  // Automatically refresh order tracking every 10 seconds
  useEffect(() => {
    if (!token || !placedOrder || tracking?.status === "DELIVERED") {
      return;
    }

    const interval = setInterval(async () => {
      try {
        const result = await trackOrder(token, placedOrder.order_id);
        setTracking(result);
        setTrackingError("");
      } catch (error) {
        setTrackingError(
          error instanceof Error
            ? error.message
            : "Unable to update order status."
        );
      }
    }, 10000);

    return () => clearInterval(interval);
  }, [token, placedOrder, tracking?.status]);

  const allergenOptions = [
    "peanuts",
    "milk",
    "gluten",
    "soy",
    "eggs",
    "shellfish",
  ];

  // Toggle allergens
  function toggleAllergen(value: string) {
    setAllergens((previous) =>
      previous.includes(value)
        ? previous.filter((item) => item !== value)
        : [...previous, value]
    );
  }

  // Refresh cart
  async function refreshCart(currentToken: string) {
    setCartLoading(true);

    try {
      const result = await getCart(currentToken);
      setCart(result);
    } catch (error) {
      console.error("Cart retrieval failed:", error);
    } finally {
      setCartLoading(false);
    }
  }

  // Create user profile
  async function saveProfile() {
    if (!city.trim() || Number(budget) <= 0) {
      setProfileMessage("Enter a valid city and budget.");
      return;
    }

    setProfileLoading(true);
    setProfileMessage("");

    try {
      const result = await createEvaluationToken({
        diet,
        allergens,
        city: city.trim(),
        budget: Number(budget),
      });

      if (!result.token) {
        throw new Error("Token was not returned.");
      }

      setToken(result.token);
      setProfileMessage("Profile created successfully!");

      await refreshCart(result.token);

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content:
            `Your food profile is ready! \n\n` +
            `Diet: ${diet}\nCity: ${city}\n` +
            `Budget: Rs.${budget}\n\n` +
            "What restaurant would you like to explore?",
        },
      ]);
    } catch (error) {
      setProfileMessage(
        error instanceof Error
          ? error.message
          : "Profile creation failed."
      );
    } finally {
      setProfileLoading(false);
    }
  }

  // Search restaurants




async function sendMessage() {
  const query = input.trim();

  if (!query || loading || !token) return;

  setMessages((previous) => [
    ...previous,
    { role: "user", content: query },
  ]);

  setInput("");
  setLoading(true);
  setMenuError("");

  try {
    const response = await sendChatMessage(
      token,
      query,
      agentSessionId ?? undefined
    );

    // Preserve the agent conversation session.
    setAgentSessionId(response.session_id);

    // Find the restaurant search MCP tool call.
    const restaurantSearchCall = [...response.tool_calls]
      .reverse()
      .find((call) => call.tool === "search_restaurants");

    let assistantMessage = response.message;

    // Extract restaurant results from the MCP response.
    if (restaurantSearchCall) {
      const result = restaurantSearchCall.result;

      let restaurantData: unknown = [];

      if (result && typeof result === "object") {
        restaurantData = (
          result as { restaurants?: unknown }
        ).restaurants ?? [];
      }

      const validRestaurants = Array.isArray(restaurantData)
        ? restaurantData.filter(isRestaurant)
        : [];

      setRestaurants(validRestaurants);
      setSelectedRestaurantId(null);
      setMenu(null);
      setMenuError("");

      // Replace the lengthy restaurant list with a short response.
      if (validRestaurants.length > 0) {
        assistantMessage =
          `I found ${validRestaurants.length} restaurants matching your preferences.\n\n` +
          "Explore the restaurant cards below and select View Menu to see available dishes.";
      } else {
        assistantMessage = response.message;
      }
    }

    // Display the assistant response and MCP activity.
    setMessages((previous) => [
      ...previous,
      {
        role: "assistant",
        content: assistantMessage,
        toolCalls: response.tool_calls.map(
          (call) => call.tool
        ),
      },
    ]);

    // Refresh cart if the agent modified it.
    if (
      response.tool_calls.some(
        (call) =>
          call.tool === "add_to_cart" ||
          call.tool === "place_order" ||
          call.tool === "cancel_order"
      )
    ) {
      await refreshCart(token);
    }
  } catch (error) {
    setMessages((previous) => [
      ...previous,
      {
        role: "assistant",
        content:
          error instanceof Error
            ? error.message
            : "Unable to contact Twiggy Genie AI Agent.",
      },
    ]);
  } finally {
    setLoading(false);
  }
}


  // Open restaurant menu

  async function openMenu(restaurant: Restaurant) {
    // Toggle the currently selected restaurant's menu.
    if (selectedRestaurantId === restaurant.id) {
      setSelectedRestaurantId(null);
      setMenu(null);
      setMenuError("");
      return;
    }

    setSelectedRestaurantId(restaurant.id);
    setMenu(null);
    setMenuError("");
    setMenuLoading(true);

    try {
      const result = await getRestaurantMenu(token, restaurant.id);
      setMenu(result);
    } catch (error) {
      setMenuError(
        error instanceof Error
          ? error.message
          : "Unable to load menu."
      );
    } finally {
      setMenuLoading(false);
    }
  }


  // Check dietary preferences and allergens
  function isDishAllowed(dish: MenuDish) {
    const dishAllergens = dish.allergens.map((item) =>
      item.toLowerCase()
    );

    const blockedAllergens = allergens.map((item) =>
      item.toLowerCase().replace(/s$/, "")
    );

    const containsAllergen = blockedAllergens.some((item) =>
      dishAllergens.some(
        (allergen) =>
          allergen === item || allergen === `${item}s`
      )
    );

    if (containsAllergen) return false;

    if (diet === "veg" && dish.veg_type !== "veg") {
      return false;
    }

    if (
      diet === "eggetarian" &&
      dish.veg_type === "nonveg"
    ) {
      return false;
    }

    if (
      diet === "jain" &&
      (dish.veg_type !== "veg" || !dish.jain_friendly)
    ) {
      return false;
    }

    return true;
  }

  // Add dish to cart
  async function handleAddToCart(dish: MenuDish) {
    if (!token || addingDish) return;

    setAddingDish(dish.id);
    setOrderPreview(null);
    setOrderError("");
    setPlacedOrder(null);

    try {
      await addToCart(token, dish.id, 1);
      await refreshCart(token);

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: `${dish.name} was added to your cart successfully!`,
        },
      ]);
    } catch (error) {
      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content:
            error instanceof Error
              ? `Unable to add ${dish.name}: ${error.message}`
              : "Unable to add this dish to your cart.",
        },
      ]);
    } finally {
      setAddingDish(null);
    }
  }

  // Preview order
  async function handlePreviewOrder() {
    if (!token || !cart || cart.items.length === 0) {
      setOrderError("Your cart is empty.");
      return;
    }

    setOrderLoading(true);
    setOrderError("");
    setOrderPreview(null);
    setPlacedOrder(null);
    setTracking(null);
    setTrackingError("");

    try {
      const result = await previewOrder(token);
      setOrderPreview(result);
    } catch (error) {
      setOrderError(
        error instanceof Error
          ? error.message
          : "Unable to preview order."
      );
    } finally {
      setOrderLoading(false);
    }
  }

  // Place order after explicit confirmation
  async function handlePlaceOrder() {
    if (!token || !orderPreview || placingOrder) return;

    setPlacingOrder(true);
    setOrderError("");

    try {
      const result = await placeOrder(
        token,
        orderPreview.confirmation_id
      );

      setPlacedOrder(result);
      setTracking(null);
      setTrackingError("");

      // Fetch the initial order status without advancing the simulator
      try {
        const initialTracking = await trackOrder(token, result.order_id);
        setTracking(initialTracking);
      } catch (trackingError) {
        setTrackingError(
          trackingError instanceof Error
            ? trackingError.message
            : "Unable to fetch initial order status."
        );
      }

      setOrderPreview(null);

      await refreshCart(token);

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content:
            `Your order has been placed successfully!\n\n` +
            `Order ID: ${result.order_id}\n` +
            `Status: ${result.status}\n` +
            `Total: Rs.${result.total}`,
        },
      ]);
    } catch (error) {
      setOrderError(
        error instanceof Error
          ? error.message
          : "Unable to place order."
      );
    } finally {
      setPlacingOrder(false);
    }
  }


  // Fetch the latest status for the placed order
  async function handleTrackOrder() {
    if (!token || !placedOrder || trackingLoading) return;

    // Stop tracking once the order is delivered
    if (tracking?.status === "DELIVERED") {
      setTrackingError("");
      return;
    }

    setTrackingLoading(true);
    setTrackingError("");

    try {
      const result = await trackOrder(token, placedOrder.order_id);
      setTracking(result);
    } catch (error) {
      setTrackingError(
        error instanceof Error
          ? error.message
          : "Unable to update order status."
      );
    } finally {
      setTrackingLoading(false);
    }
  }

  // Cancel only when the backend allows cancellation
  async function handleCancelOrder() {
    if (!token || !tracking || cancellingOrder) return;

    if (!["PLACED", "ACCEPTED"].includes(tracking.status)) {
      setTrackingError("This order can no longer be cancelled.");
      return;
    }

    setCancellingOrder(true);
    setTrackingError("");

    try {
      const result = await cancelOrder(token, tracking.order_id);
      setTracking((previous) =>
        previous ? { ...previous, status: result.status } : previous
      );
    } catch (error) {
      setTrackingError(
        error instanceof Error ? error.message : "Unable to cancel order."
      );
    } finally {
      setCancellingOrder(false);
    }
  }

  const allowedDishes =
    menu?.menu.filter(isDishAllowed) ?? [];
  return (
    <main className="min-h-screen bg-[#f5f6ef] text-[#24251f]">

      {/* Header */}
      <header className="sticky top-0 z-30 flex min-h-20 items-center justify-between border-b border-[#e8eadf] bg-white/90 px-6 py-4 shadow-sm backdrop-blur-xl md:px-12">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#d9f36a] text-2xl">
            {"\uD83C\uDF3F"}
          </div>

          <div>
            <h1 className="text-xl font-bold">
              Twiggy Genie
            </h1>
            <p className="text-xs text-gray-500">
              Your intelligent food companion
            </p>
          </div>
        </div>

        <span
          className={`rounded-full px-4 py-2 text-sm ${
            token
              ? "bg-green-50 text-green-700"
              : "bg-gray-100 text-gray-600"
          }`}
        >
          {token
            ? "\u2713 Profile active"
            : "\uD83D\uDC64 Profile not created"}
        </span>
      </header>

      {/* Premium Welcome Section */}
      <section className="relative mx-auto mt-8 w-full max-w-[1440px] overflow-hidden px-4 md:px-8">
        <div className="relative overflow-hidden rounded-[32px] bg-[#263b2b] px-6 py-10 text-white shadow-[0_20px_55px_rgba(38,59,43,0.16)] md:px-12 md:py-14">
          <div className="pointer-events-none absolute -right-20 -top-28 h-80 w-80 rounded-full border border-white/10" />
          <div className="pointer-events-none absolute -right-8 -top-16 h-64 w-64 rounded-full border border-white/10" />

          <div className="relative max-w-3xl">
            <span className="inline-flex rounded-full border border-white/20 bg-white/10 px-4 py-2 text-[10px] font-semibold tracking-[0.2em] text-[#dce8b8]">
              YOUR PERSONAL FOOD COMPANION
            </span>

            <h2 className="mt-7 max-w-2xl text-4xl font-semibold leading-tight tracking-tight md:text-6xl">
              Good food.
              <span className="block text-[#dce8b8]">
                Better choices.
              </span>
            </h2>

            <p className="mt-5 max-w-xl text-sm leading-7 text-white/75 md:text-base">
              Discover restaurants, explore delicious menus and find food
              that fits your taste, budget and dietary preferences.
            </p>

            <div className="mt-8 flex flex-wrap gap-3">
              <button
                type="button"
                onClick={() => {
                  document.getElementById("twiggy-chat-input")?.focus();
                }}
                className="rounded-full bg-[#dce8b8] px-6 py-3 text-sm font-semibold text-[#263b2b] shadow-lg transition hover:-translate-y-0.5 hover:bg-white"
              >
                Explore restaurants {"\u2192"}
              </button>

              <span className="rounded-full border border-white/20 px-5 py-3 text-sm text-white/80">
                 Personalised food discovery
              </span>
            </div>
          </div>

          <div className="relative mt-10 flex flex-wrap gap-3 border-t border-white/15 pt-6 text-xs text-white/70 md:mt-12">
            <span>{"\u2728"} Smart recommendations</span>
            <span>|</span>
            <span>Dietary-aware discovery</span>
            <span>|</span>
            <span>Easy ordering</span>
          </div>
        </div>
      </section>
      <div className="mx-auto grid max-w-[1440px] gap-6 px-4 py-7 md:px-8 lg:grid-cols-[minmax(0,1fr)_340px]">

        {/* Chat Section */}
        <section className="flex min-h-[55vh] md:min-h-[75vh] flex-col overflow-hidden rounded-[28px] border border-[#e8eadf] bg-white shadow-[0_8px_35px_rgba(45,55,35,0.06)]">

          <div className="border-b border-[#edf0e7] bg-gradient-to-r from-white to-[#f8faF3] px-6 py-6">
            <h2 className="text-lg font-semibold">
              Your food assistant
            </h2>
            <p className="mt-1 text-sm text-gray-500">
              Discover restaurants and explore menus.
            </p>
          </div>

          <div className="flex flex-1 flex-col gap-6 overflow-y-auto bg-[#fcfcf9] p-5 md:p-7">

            {/* Messages */}
            {messages.map((message, index) => (
              <div
                key={index}
                className={`flex ${
                  message.role === "user"
                    ? "justify-end"
                    : "justify-start"
                }`}
              >
                <div
                  className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-5 py-3 text-sm leading-7 ${
                    message.role === "user"
                      ? "bg-[#25291e] text-white"
                      : "bg-[#f4f5ef] text-gray-800"
                  }`}
                >
                  {message.role === "assistant" ? (
                    <div className="message-markdown">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {message.content}
                      </ReactMarkdown>
                    </div>
                  ) : (
                    message.content
                  )}
                </div>
              </div>
            ))}

            {loading && (
              <p className="text-sm text-gray-400">
                Searching restaurants...
              </p>
            )}

            {menuLoading && (
              <p className="text-sm text-gray-500">
                Loading menu...
              </p>
            )}

            {menuError && (
              <p className="text-sm text-red-600">
                {menuError}
              </p>
            )}



          {/* Restaurant Results */}
          {restaurants.length > 0 && (
            <div className="space-y-6">

              {/* Restaurant Grid */}
              <section className="space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-lg font-bold">
                    Restaurants for you
                  </h3>

                  <span className="text-xs text-gray-500">
                    {restaurants.length} found
                  </span>
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  {restaurants.map((restaurant) => (
                    <div
                      key={restaurant.id}
                      className={`group flex flex-col rounded-3xl border bg-white p-5 shadow-[0_4px_18px_rgba(45,55,35,0.04)] transition-all duration-300 hover:-translate-y-1 hover:shadow-[0_12px_28px_rgba(45,55,35,0.10)] ${
                        selectedRestaurantId === restaurant.id
                          ? "sm:col-span-2 border-[#9bb64a] ring-2 ring-[#e9f0d9]"
                          : "border-gray-200"
                      }`}
                    >
                      <div className="relative mb-5 flex min-h-[125px] items-end overflow-hidden rounded-2xl bg-gradient-to-br from-[#263b2b] via-[#405b3b] to-[#82936a] p-5">
                        <div className="pointer-events-none absolute -right-5 -top-12 h-40 w-40 rounded-full border border-white/20" />
                        <div className="pointer-events-none absolute -right-2 -top-8 h-28 w-28 rounded-full border border-white/15" />

                        <div className="relative">
                          <span className="text-[10px] font-semibold uppercase tracking-[0.2em] text-[#e0e9b9]">
                            EXPLORE THE FLAVOUR
                          </span>

                          <p className="mt-2 text-xl font-semibold text-white">
                            {restaurant.cuisine}
                          </p>

                          <p className="mt-1 text-xs text-white/75">
                            Discover in {restaurant.city}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <h4 className="font-bold text-gray-900">
                            {restaurant.name}
                          </h4>

                          <p className="mt-1 text-xs text-gray-500">
                            {restaurant.cuisine} | {restaurant.city}
                          </p>
                        </div>

                        <span
                          className={`shrink-0 rounded-full px-3 py-1 text-xs font-medium ${
                            restaurant.is_open
                              ? "bg-green-50 text-green-700"
                              : "bg-red-50 text-red-600"
                          }`}
                        >
                          {restaurant.is_open ? "Open" : "Closed"}
                        </span>
                      </div>

                      {(() => {
                        const description = inspectRestaurantDescription(
                          restaurant.description
                        );

                        if (!description.text) return null;

                        if (description.suspicious) {
                          return (
                            <p className="mt-3 text-xs text-amber-700">
                              Restaurant description unavailable pending review.
                            </p>
                          );
                        }

                        return (
                          <p className="mt-3 line-clamp-2 text-sm leading-6 text-gray-600">
                            {description.text}
                          </p>
                        );
                      })()}

                      <div className="mt-auto flex items-center justify-between border-t border-gray-100 pt-3">
                        <div>
                          <p className="text-sm font-semibold text-gray-800">
                            {"\u2605"} {restaurant.rating.toFixed(1)}
                          </p>

                          <p className="mt-1 text-xs text-gray-500">
                            {"\u20B9".repeat(
                              Math.max(
                                1,
                                Math.min(4, restaurant.price_band)
                              )
                            )}
                          </p>
                        </div>

                        <button
                          onClick={() => openMenu(restaurant)}
                          disabled={menuLoading}
                          className="rounded-xl bg-[#34452a] px-4 py-2.5 text-xs font-semibold text-white hover:bg-[#26351f] disabled:opacity-50"
                        >
                          {selectedRestaurantId === restaurant.id
                            ? "Hide Menu \u2191"
                            : "View Menu \u2192"}
                                                </button>
                      </div>

                      {selectedRestaurantId === restaurant.id && (
                        <section className="mt-5 w-full min-w-0 rounded-2xl border border-[#dce6c8] bg-[#fbfcf8] p-4 shadow-sm">
                          <div className="flex items-center justify-between gap-3 border-b border-gray-200 pb-4">
                            <div>
                              <p className="text-xs font-semibold uppercase tracking-wider text-[#70864b]">
                                Restaurant Menu
                              </p>
                              <h3 className="mt-1 text-lg font-bold text-gray-900">
                                {restaurant.name}
                              </h3>
                            </div>

                            <button
                              onClick={() => {
                                setSelectedRestaurantId(null);
                                setMenu(null);
                                setMenuError("");
                              }}
                              className="rounded-xl border border-gray-200 bg-white px-3 py-2 text-xs font-semibold text-gray-700"
                            >
                            </button>
                          </div>

                          {menuLoading && (
                            <p className="py-6 text-center text-sm text-gray-500">
                              Loading menu...
                            </p>
                          )}

                          {menuError && (
                            <p className="mt-4 rounded-xl bg-red-50 p-4 text-sm text-red-600">
                              {menuError}
                            </p>
                          )}

                          {menu && menu.restaurant_id === restaurant.id && (
                            <>
                              <div className="mt-4 rounded-xl bg-[#eff5dd] p-3">
                                <h4 className="font-semibold text-gray-900">
                                  Available dishes
                                </h4>
                                <p className="mt-1 text-xs text-gray-600">
                                  {allowedDishes.length} dishes available
                                </p>
                              </div>

                              {allowedDishes.length === 0 ? (
                                <p className="mt-4 rounded-xl bg-white p-4 text-sm text-gray-500">
                                  No dishes match your current dietary preferences and allergen restrictions.
                                </p>
                              ) : (
                                <div className="mt-4 grid grid-cols-1 gap-3">
                                  {allowedDishes.map((dish) => (
                                    <div
                                      key={dish.id}
                                      className="rounded-xl border border-gray-200 bg-white p-4"
                                    >
                                      <div className="flex items-start justify-between gap-3">
                                        <div>
                                          <h4 className="font-semibold text-gray-900">
                                            {dish.name}
                                          </h4>
                                          <div className="mt-2 flex flex-wrap gap-2">
                                            <span
                                              className={`rounded-full px-2 py-1 text-xs ${
                                                dish.veg_type === "veg"
                                                  ? "bg-green-50 text-green-700"
                                                  : "bg-red-50 text-red-700"
                                              }`}
                                            >
                                              {dish.veg_type === "veg"
                                                ? "Vegetarian"
                                                : dish.veg_type === "egg"
                                                  ? "Contains egg"
                                                  : "Non-vegetarian"}
                                            </span>

                                            {dish.jain_friendly && (
                                              <span className="rounded-full bg-green-50 px-2 py-1 text-xs text-green-700">
                                                Jain-friendly
                                              </span>
                                            )}
                                          </div>
                                        </div>

                                        <span className="shrink-0 font-bold text-gray-900">
                                          Rs.{dish.price}
                                        </span>
                                      </div>

                                      <p className="mt-3 text-xs text-gray-500">
                                        Spice: {dish.spice_level}/5 | Prep: {dish.prep_minutes} min | {"\u2605"} {dish.rating}
                                      </p>

                                      <p className="mt-2 text-xs text-gray-500">
                                        Allergens:{" "}
                                        {dish.allergens.length
                                          ? dish.allergens.join(", ")
                                          : "None listed"}
                                      </p>

                                      <button
                                        onClick={() => handleAddToCart(dish)}
                                        disabled={addingDish === dish.id}
                                        className="mt-4 w-full rounded-xl bg-[#34452a] px-4 py-3 text-sm font-semibold text-white shadow-sm transition-all duration-200 hover:bg-[#26351f] hover:shadow-md active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50"
                                      >
                                        {addingDish === dish.id
                                          ? "Adding..."
                                          : "Add to cart +"}
                                      </button>
                                    </div>
                                  ))}
                                </div>
                              )}
                            </>
                          )}
                        </section>
                      )}
                    </div>
                  ))}
                </div>
              </section>
            </div>
          )}
          </div>
          {/* Chat Input */}
          <div className="border-t border-gray-100 p-4">
            <div className="flex gap-3 rounded-2xl border border-gray-200 p-2">

              <input
                value={input}
                onChange={(event) => setInput(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter") sendMessage();
                }}
                disabled={!token || loading}
                placeholder={
                  token
                    ? "Ask Twiggy Genie anything..."
                    : "Create your profile first..."
                }
                className="min-w-0 flex-1 bg-transparent px-3 py-3 text-sm outline-none"
              />

              <button
                onClick={sendMessage}
                disabled={!token || !input.trim() || loading}
                className="rounded-xl bg-[#25291e] px-5 py-3 text-sm text-white disabled:opacity-40"
              >
                Send {"\u2191"}
              </button>

            </div>
          </div>
        </section>

        {/* Right Panel */}
        <aside className="h-fit space-y-6">

          {/* Profile Panel */}
          <div className="rounded-[28px] border border-[#e8eadf] bg-white p-6 shadow-[0_6px_24px_rgba(45,55,35,0.05)] transition-shadow duration-300 hover:shadow-[0_10px_30px_rgba(45,55,35,0.08)]">

            <h2 className="text-lg font-semibold">
               Food preferences
            </h2>

            <p className="mt-1 text-sm text-gray-500">
              {token
                ? "Your food preferences are saved and active."
                : "Create your profile before ordering."}
            </p>

            <div className="mt-5 space-y-4">

              <div>
                <label className="mb-2 block text-sm font-medium">
                  Dietary preference
                </label>

                <select
                  value={diet}
                  disabled={!!token}
                  onChange={(event) =>
                    setDiet(event.target.value as Diet)
                  }
                  className="w-full rounded-xl border border-gray-200 p-3 text-sm disabled:bg-gray-100"
                >
                  <option value="veg">Vegetarian</option>
                  <option value="jain">Jain</option>
                  <option value="eggetarian">Eggetarian</option>
                  <option value="nonveg">Non-vegetarian</option>
                </select>
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium">
                  City
                </label>

                <input
                  value={city}
                  disabled={!!token}
                  onChange={(event) => setCity(event.target.value)}
                  placeholder="Enter your city"
                  className="w-full rounded-xl border border-gray-200 p-3 text-sm disabled:bg-gray-100"
                />
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium">
                  Budget (Rs.)
                </label>

                <input
                  type="number"
                  min="1"
                  value={budget}
                  disabled={!!token}
                  onChange={(event) => setBudget(event.target.value)}
                  className="w-full rounded-xl border border-gray-200 p-3 text-sm disabled:bg-gray-100"
                />
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium">
                  Allergens to avoid
                </label>

                <div className="grid grid-cols-2 gap-3">
                  {allergenOptions.map((allergen) => (
                    <label
                      key={allergen}
                      className="flex items-center gap-2 text-sm"
                    >
                      <input
                        type="checkbox"
                        checked={allergens.includes(allergen)}
                        disabled={!!token}
                        onChange={() => toggleAllergen(allergen)}
                      />

                      <span className="capitalize">
                        {allergen}
                      </span>
                    </label>
                  ))}
                </div>
              </div>

              <button
                onClick={saveProfile}
                disabled={profileLoading || !!token}
                className="w-full rounded-xl bg-[#25291e] py-3 font-medium text-white disabled:opacity-50"
              >
                {profileLoading
                  ? "Creating profile..."
                  : token
                  ? "Profile created \u2713"
                  : "Create my profile"}
              </button>

              {profileMessage && (
                <p
                  className={`text-sm ${
                    token
                      ? "text-green-700"
                      : "text-red-600"
                  }`}
                >
                  {profileMessage}
                </p>
              )}
            </div>
          </div>

          {/* Cart Panel */}
          <div className="rounded-[28px] border border-[#e8eadf] bg-white p-6 shadow-[0_6px_24px_rgba(45,55,35,0.05)] transition-shadow duration-300 hover:shadow-[0_10px_30px_rgba(45,55,35,0.08)]">

            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold">
                Your cart
              </h2>

              <span className="rounded-full bg-[#eff5dd] px-3 py-1 text-xs text-[#526b21]">
                {cart?.items.reduce(
                  (sum, item) => sum + item.quantity,
                  0
                ) ?? 0} items
              </span>
            </div>

            {cartLoading ? (
              <p className="my-8 text-center text-sm text-gray-500">
                Loading cart...
              </p>
            ) : cart && cart.items.length > 0 ? (
              <div className="mt-6 space-y-4">

                {cart.items.map((item) => (
                  <div
                    key={item.dish_id}
                    className="flex items-start justify-between gap-3 rounded-2xl border border-[#e8eadf] bg-gradient-to-br from-white to-[#f8faf3] p-4 text-sm shadow-sm transition-all duration-200 hover:border-[#cbd8ae] hover:shadow-md"
                  >
                    <div className="min-w-0">
                      <p className="font-semibold text-[#26351f]">
                        {item.dish_name}
                      </p>

                      <span className="mt-2 inline-flex rounded-full bg-[#eff5dd] px-3 py-1 text-xs font-medium text-[#526b21]">
                        Qty: {item.quantity}
                      </span>
                    </div>

                    <span className="shrink-0 font-bold text-[#34452a]">
                      Rs.{item.subtotal}
                    </span>
                  </div>
                ))}

                <div className="rounded-2xl border border-[#e7e9e1] bg-[#f7f8f3] p-4">
                  <div className="flex items-center justify-between text-sm text-gray-600">
                    <span>Budget</span>
                    <span className="font-medium text-gray-800">
                      Rs.{cart.budget}
                    </span>
                  </div>

                  <div className="mt-4 flex items-center justify-between border-t border-[#e1e5d8] pt-4">
                    <span className="text-base font-semibold text-[#26351f]">
                      Total amount
                    </span>

                    <span className="text-xl font-bold text-[#34452a]">
                      Rs.{cart.total}
                    </span>
                  </div>

                  <div className="mt-3">
                    <span
                      className={`inline-flex rounded-full px-3 py-1 text-xs font-semibold ${
                        cart.within_budget
                          ? "bg-green-100 text-green-800"
                          : "bg-red-100 text-red-700"
                      }`}
                    >
                      {cart.within_budget
                        ? "\u2713 Within your budget"
                        : "\u26A0 Over your budget"}
                    </span>
                  </div>
                </div>
              </div>
            ) : (
              <div className="my-8 text-center">
                <div className="mb-4 inline-flex h-16 w-16 items-center justify-center rounded-2xl bg-[#f1f5e7] text-3xl">{"\uD83D\uDED2"}</div>

                <h3 className="font-semibold">
                  Your cart is empty
                </h3>

                <p className="mt-2 text-sm text-gray-500">
                  Add dishes from a restaurant menu.
                </p>
              </div>
            )}

            {/* Dietary Protection */}
            <div className="mt-6 rounded-2xl bg-[#f5f8ec] p-4">
              <p className="text-sm font-semibold">
                 Dietary protection
              </p>

              <p className="mt-1 text-xs leading-5 text-gray-500">
                Your backend validates dietary preferences and allergens when adding dishes.
              </p>
            </div>

            {/* Preview Order Button */}
            <button
              onClick={handlePreviewOrder}
              disabled={
                !token ||
                !cart ||
                cart.items.length === 0 ||
                orderLoading
              }
              className="mt-5 w-full rounded-xl bg-[#34452a] px-4 py-3 text-sm font-semibold text-white shadow-sm transition-all duration-200 hover:bg-[#26351f] hover:shadow-md active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-40"
            >
              {orderLoading
                ? "Preparing order..."
                : "Preview Order"}
            </button>

            {orderError && (
              <p className="mt-3 text-sm text-red-600">
                {orderError}
              </p>
            )}

            {/* Order Preview */}
            {orderPreview && (
              <div className="mt-5 rounded-3xl border border-[#dce7c5] bg-gradient-to-br from-[#f8faef] to-white p-5 shadow-sm">

                <h3 className="text-lg font-semibold">
                  Review your order
                </h3>

                <p className="mt-1 text-xs text-gray-500">
                  Check your items and total before confirming.
                </p>

                <div className="mt-4 space-y-3">
                  {orderPreview.items.map((item) => (
                    <div
                      key={item.dish_id}
                      className="flex items-start justify-between gap-3 rounded-xl border border-[#e7e9e1] bg-white p-3 text-sm"
                    >
                      <div className="min-w-0">
                        <p className="font-semibold text-[#26351f]">
                          {item.dish_name}
                        </p>

                        <p className="mt-1 text-xs text-gray-500">
                          Quantity: {item.quantity}
                        </p>
                      </div>

                      <span className="shrink-0 font-bold text-[#34452a]">
                        Rs.{item.subtotal}
                      </span>
                    </div>
                  ))}
                </div>

                <div className="mt-4 border-t border-gray-200 pt-4">
                  <div className="flex justify-between font-bold">
                    <span>Total</span>
                    <span>Rs.{orderPreview.total}</span>
                  </div>
                </div>

                <p className="mt-3 text-xs text-gray-600">
                  Your order is not placed yet. Review it before proceeding.
                </p>

                <button
                  onClick={() => {
                    setOrderError("");
                    setOrderPreview(null);
                  }}
                  className="mt-4 w-full rounded-xl border border-gray-300 py-2 text-sm font-medium"
                >
                  Edit Cart
                </button>

                <button
                  onClick={handlePlaceOrder}
                  disabled={placingOrder}
                  className="mt-3 w-full rounded-xl bg-[#34452a] px-4 py-3 text-sm font-bold text-white shadow-sm transition-all duration-200 hover:bg-[#26351f] hover:shadow-md active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {placingOrder
                    ? "Placing order..."
                    : "Yes, Confirm and Place Order"}
                </button>
              </div>
            )}

            {/* Successful Order */}
            {placedOrder && (
              <div className="mt-5 rounded-3xl border border-[#cfe5c8] bg-gradient-to-br from-[#f0f9ed] to-white p-5 shadow-sm">

                <h3 className="font-semibold text-green-800">
                  Order placed successfully!
                </h3>

                <p className="mt-3 break-all text-sm text-gray-700">
                  Order ID: {placedOrder.order_id}
                </p>

                <p className="mt-2 text-sm text-gray-700">
                  Status: {tracking?.status ?? placedOrder.status}
                </p>

                <p className="mt-2 text-sm font-semibold text-gray-800">
                  Total: Rs.{placedOrder.total}
                </p>
              </div>
            )}

            {/* Order Tracking */}
            {placedOrder && (
              <div className="mt-5 rounded-3xl border border-[#e8eadf] bg-white p-5 shadow-[0_6px_24px_rgba(45,55,35,0.05)]">
                <h3 className="text-lg font-semibold">Track your order</h3>

                <p className="mt-1 break-all text-xs text-gray-500">
                  Order ID: {placedOrder.order_id}
                </p>

                <button
                  onClick={handleTrackOrder}
                  disabled={trackingLoading || tracking?.status === "DELIVERED"}
                  className="mt-4 w-full rounded-xl bg-[#25291e] py-3 text-sm font-medium text-white disabled:opacity-50"
                >
                  {trackingLoading
                    ? "Checking status..."
                    : tracking?.status === "DELIVERED"
                      ? "Order delivered"
                      : "Refresh order status"}
                </button>

                {trackingError && (
                  <p className="mt-3 text-sm text-red-600">{trackingError}</p>
                )}

                {tracking && (
                  <div className="mt-4 rounded-2xl border border-[#e8eadf] bg-gradient-to-br from-[#f5f8ec] to-white p-4">
                    <p className="text-xs text-gray-500">Current status</p>
                    <p className="mt-1 text-lg font-bold">
                      {tracking.status.replaceAll("_", " ")}
                    </p>
                    <p className="mt-2 text-sm text-gray-600">
                      Total: Rs.{tracking.total}
                    </p>

                    {tracking.status === "CANCELLED" ? (
                      <p className="mt-4 text-sm font-medium text-red-600">
                        This order has been cancelled.
                      </p>
                    ) : (
                      <div className="mt-4 space-y-3">
                        {(
                          [
                            "PLACED",
                            "ACCEPTED",
                            "PREPARING",
                            "OUT_FOR_DELIVERY",
                            "DELIVERED",
                          ] as const
                        ).map((status, index, statuses) => {
                          const currentIndex = statuses.indexOf(
                            tracking.status as (typeof statuses)[number]
                          );
                          const completed = currentIndex >= index;

                          return (
                            <div key={status} className="flex items-center gap-3">
                              <span
                                className={`flex h-7 w-7 items-center justify-center rounded-full text-xs ${
                                  completed
                                    ? "bg-green-600 text-white"
                                    : "bg-gray-200 text-gray-500"
                                }`}
                              >
                                {completed ? "?" : index + 1}
                              </span>
                              <span className="text-sm">
                                {status.replaceAll("_", " ")}
                              </span>
                            </div>
                          );
                        })}
                      </div>
                    )}

                    {["PLACED", "ACCEPTED"].includes(tracking.status) && (
                      <button
                        onClick={handleCancelOrder}
                        disabled={cancellingOrder}
                        className="mt-5 w-full rounded-xl border border-red-300 py-2 text-sm font-medium text-red-600 disabled:opacity-50"
                      >
                        {cancellingOrder ? "Cancelling..." : "Cancel order"}
                      </button>
                    )}
                  </div>
                )}
              </div>
            )}

          </div>
        </aside>
      </div>

      <footer className="pb-6 text-center text-xs text-gray-400">
        Twiggy Genie | Powered by AI and Model Context Protocol
      </footer>

    </main>
  );
}
