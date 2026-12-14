import coldBrewImg from '../assets/product-cold-brew.jpg'
import instantCoffeeImg from '../assets/product-instant-coffee.svg'
import roastedBeansImg from '../assets/product-roasted-beans.jpg'

export const COFFEE_PRODUCTS = [
  {
    id: 'classic-cold-brew',
    name: 'Classic Cold Brew',
    quantity: '6 × 200 ml',
    price: 540,
    mrp: 600,
    description:
      'Ready-to-drink cold brew. Serve chilled, over ice, or with milk. Keep refrigerated at 2–6°C and finish within 7 days of opening.',
    image: coldBrewImg,
    alt: 'Amber glass bottle of cold brew coffee beside an iced glass on a warm cream stone surface',
    isIllustration: false,
  },
  {
    id: 'roasted-coffee-beans',
    name: 'Roasted Coffee Beans',
    quantity: '250 g',
    price: 399,
    mrp: null,
    description:
      'Whole roasted beans you can grind to match your preferred brewing method. Store in an airtight container away from sunlight and use within 4 weeks.',
    image: roastedBeansImg,
    alt: 'Dark-roasted whole coffee beans spilling from a minimalist kraft pouch onto a cream ceramic surface',
    isIllustration: false,
  },
  {
    id: 'instant-coffee',
    name: 'Instant Coffee',
    quantity: '50 g',
    price: 249,
    mrp: null,
    description:
      'Quick everyday coffee. Stir one teaspoon into 150–200 ml of hot water or milk and adjust to your taste.',
    image: instantCoffeeImg,
    alt: 'Minimalist illustration of an amber instant coffee jar beside a warm ceramic mug',
    isIllustration: true,
  },
]
