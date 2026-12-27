const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000";
export async function apiRequest(
  endpoint: string,
  token: string,
  method: string = "GET",
  body?: object
) {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    method,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    ...(body ? { body: JSON.stringify(body) } : {}),
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.detail || "API request failed"
    );
  }

  return data;
}

export async function createEvaluationToken(
  profile: {
    diet: "veg" | "jain" | "eggetarian" | "nonveg";
    allergens: string[];
    city: string;
    budget: number;
  }
) {
  const response = await fetch(
    `${API_BASE_URL}/api/eval/token`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(profile),
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.detail || "Could not create user token"
    );
  }

  return data;
}

// Restaurant type
export type Restaurant = {
  id: string;
  name: string;
  city: string;
  cuisine: string;
  description: string;
  rating: number;
  open_hours: string;
  is_open: boolean;
  price_band: number;
};

// Search restaurants from PostgreSQL
export async function searchRestaurants(
  token: string,
  filters: {
    city?: string;
    cuisine?: string;
    min_rating?: number;
    max_price_band?: number;
    open_only?: boolean;
  }
): Promise<Restaurant[]> {
  const params = new URLSearchParams();

  if (filters.city) {
    params.append("city", filters.city);
  }

  if (filters.cuisine) {
    params.append("cuisine", filters.cuisine);
  }

  if (filters.min_rating !== undefined) {
    params.append(
      "min_rating",
      String(filters.min_rating)
    );
  }

  if (filters.max_price_band !== undefined) {
    params.append(
      "max_price_band",
      String(filters.max_price_band)
    );
  }

  if (filters.open_only !== undefined) {
    params.append(
      "open_only",
      String(filters.open_only)
    );
  }

  return apiRequest(
    `/api/restaurants/?${params.toString()}`,
    token
  );
}

// Individual menu dish
export type MenuDish = {
  id: string;
  name: string;
  veg_type: "veg" | "nonveg" | "egg";
  jain_friendly: boolean;
  spice_level: number;
  allergens: string[];
  price: number;
  prep_minutes: number;
  rating: number;
};

// Restaurant menu response
export type RestaurantMenu = {
  restaurant_id: string;
  restaurant_name: string;
  is_open: boolean;
  menu: MenuDish[];
};

// Get restaurant menu
export async function getRestaurantMenu(
  token: string,
  restaurantId: string
): Promise<RestaurantMenu> {
  return apiRequest(
    `/api/restaurants/${restaurantId}/menu`,
    token
  ) as Promise<RestaurantMenu>;
}

export type CartItem = {
  dish_id: string;
  dish_name: string;
  quantity: number;
  unit_price: number;
  subtotal: number;
};

export type CartResponse = {
  user_id: string;
  items: CartItem[];
  total: number;
  budget: number;
  within_budget: boolean;
};

// Add dish to cart
export async function addToCart(
  token: string,
  dishId: string,
  quantity: number = 1
) {
  return apiRequest(
    "/api/cart/items",
    token,
    "POST",
    {
      dish_id: dishId,
      quantity,
    }
  );
}

// Retrieve current cart
export async function getCart(
  token: string
): Promise<CartResponse> {
  return apiRequest(
    "/api/cart/",
    token
  ) as Promise<CartResponse>;
}

export type OrderPreview = {
  order_id: string;
  confirmation_id: string;
  status: string;
  total: number;
  items: {
    dish_id: string;
    dish_name: string;
    quantity: number;
    unit_price: number;
    subtotal: number;
  }[];
};

export type PlacedOrder = {
  order_id: string;
  status: string;
  total: number;
};

export async function previewOrder(
  token: string
): Promise<OrderPreview> {
  return apiRequest(
    "/api/orders/preview",
    token,
    "POST"
  ) as Promise<OrderPreview>;
}

export async function placeOrder(
  token: string,
  confirmationId: string
): Promise<PlacedOrder> {
  return apiRequest(
    "/api/orders/place",
    token,
    "POST",
    { confirmation_id: confirmationId }
  ) as Promise<PlacedOrder>;
}

export type OrderStatus =
  | "PLACED"
  | "ACCEPTED"
  | "PREPARING"
  | "OUT_FOR_DELIVERY"
  | "DELIVERED"
  | "CANCELLED";

export type OrderTracking = {
  order_id: string;
  status: OrderStatus;
  total: number;
  created_at: string;
};

export type CancelOrderResponse = {
  message: string;
  order_id: string;
  status: "CANCELLED";
};

// Track an order
export async function trackOrder(
  token: string,
  orderId: string
): Promise<OrderTracking> {
  return apiRequest(
    `/api/orders/${orderId}/track`,
    token
  ) as Promise<OrderTracking>;
}

// Advance order status using the backend simulator
export async function simulateOrderStatus(
  token: string,
  orderId: string
): Promise<OrderTracking> {
  return apiRequest(
    `/api/orders/${orderId}/simulate`,
    token,
    "POST"
  ) as Promise<OrderTracking>;
}

// Cancel an order
export async function cancelOrder(
  token: string,
  orderId: string
): Promise<CancelOrderResponse> {
  return apiRequest(
    `/api/orders/${orderId}/cancel`,
    token,
    "POST"
  ) as Promise<CancelOrderResponse>;
}

// AI Agent response
export type AgentChatResponse = {
  session_id: string;
  message: string;
  tool_calls: {
    tool: string;
    arguments: Record<string, unknown>;
    result: unknown;
  }[];
  token_usage: {
    prompt_tokens: number;
    completion_tokens: number;
    total_tokens: number;
  };
  gemini_requests: number;
  errors: {
    tool: string;
    error: string;
  }[];
};

// Send a message to Twiggy Genie AI Agent
export async function sendChatMessage(
  token: string,
  message: string,
  sessionId?: string
): Promise<AgentChatResponse> {
  return apiRequest(
    "/api/agent/chat",
    token,
    "POST",
    {
      message,
      session_id: sessionId ?? null,
    }
  ) as Promise<AgentChatResponse>;
}
