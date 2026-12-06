// Display order, labels and sidebar icons. Slugs must match the API's categories.
export const CATEGORIES = [
  { slug: "personal", label: "Personal Blogs", icon: "personal-icon.png" },
  { slug: "travel", label: "Travel Reviews", icon: "travel-icon.png" },
  { slug: "movies", label: "Movie Reviews", icon: "movies-icon.png" },
  { slug: "books", label: "Book Reviews", icon: "books-icon.png" },
  { slug: "food", label: "Restaurant Reviews", icon: "food-icon.png" },
];
export const categoryLabel = (slug) => CATEGORIES.find((c) => c.slug === slug)?.label ?? slug;
