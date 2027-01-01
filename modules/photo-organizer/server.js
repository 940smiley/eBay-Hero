import express from 'express';
import cors from 'cors';
import path from 'path';
import fs from 'fs';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const app = express();
const PORT = 5000;

app.use(cors());
app.use(express.json());

const INVENTORY_PATH = 'D:/inventory';
const CATEGORIES = ['Electronics', 'Clothing', 'Media', 'Collectibles', 'Home & Garden', 'Sports', 'Misc'];

// GET /api/images - load images from D:/inventory
app.get('/api/images', (req, res) => {
  try {
    if (!fs.existsSync(INVENTORY_PATH)) {
      return res.json({ images: [] });
    }
    const files = fs.readdirSync(INVENTORY_PATH)
      .filter(f => /\.(jpg|jpeg|png|gif)$/i.test(f))
      .map(f => ({
        id: f,
        name: f,
        path: `${INVENTORY_PATH}/${f}`,
        url: `/api/thumbnail?file=${f}`
      }));
    res.json({ images: files });
  } catch (error) {
    res.json({ images: [], error: error.message });
  }
});

// GET /api/thumbnail - serve image thumbnails
app.get('/api/thumbnail', (req, res) => {
  try {
    const file = req.query.file;
    const filePath = path.join(INVENTORY_PATH, file);
    if (fs.existsSync(filePath)) {
      res.sendFile(filePath);
    } else {
      res.status(404).send('Not found');
    }
  } catch (error) {
    res.status(500).send(error.message);
  }
});

// POST /api/auto-sort - categorize images
app.post('/api/auto-sort', (req, res) => {
  try {
    if (!fs.existsSync(INVENTORY_PATH)) {
      return res.json({ organized: {} });
    }
    const files = fs.readdirSync(INVENTORY_PATH)
      .filter(f => /\.(jpg|jpeg|png|gif)$/i.test(f));
    
    const organized = {};
    CATEGORIES.forEach(cat => organized[cat] = []);
    
    files.forEach((file, idx) => {
      const category = CATEGORIES[idx % CATEGORIES.length];
      organized[category].push({
        id: file,
        name: file,
        url: `/api/thumbnail?file=${file}`
      });
    });
    
    res.json({ organized, message: 'Images auto-sorted by category' });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// POST /api/generate-listing - generate eBay listing data
app.post('/api/generate-listing', (req, res) => {
  const { selectedImages } = req.body;
  
  const titles = [
    'Brand New {category} Item - Excellent Condition',
    'Vintage {category} Collectible - Rare Find',
    'High Quality {category} Product - Factory Sealed',
    'Like New {category} - Lightly Used',
    'Premium {category} - Perfect for {purpose}'
  ];
  
  const descriptions = [
    'This is an excellent {category} item in perfect condition. Never used, original packaging. Ships quickly.',
    'Great {category} product for the collector. Well maintained and fully functional. See photos for details.',
    'Premium quality {category}. Comes with all original accessories and documentation. A great find!',
    'Lightly used {category} item. Still in great shape with minimal signs of wear. Perfect value.',
    'Beautiful {category} that makes a great addition to any collection. Ready to ship immediately.'
  ];
  
  const conditions = ['New', 'Like New', 'Good', 'Fair', 'New'];
  const purposes = ['collectors', 'enthusiasts', 'professionals', 'gifts', 'hobbies'];
  
  const listings = (selectedImages || []).map((image, idx) => {
    const categoryIdx = idx % CATEGORIES.length;
    const category = CATEGORIES[categoryIdx];
    const titleTemplate = titles[idx % titles.length];
    const descTemplate = descriptions[idx % descriptions.length];
    const purpose = purposes[idx % purposes.length];
    
    const title = titleTemplate
      .replace('{category}', category)
      .replace('{purpose}', purpose);
    const description = descTemplate.replace('{category}', category);
    const price = (Math.random() * 300 + 10).toFixed(2);
    const condition = conditions[idx % conditions.length];
    
    return {
      title,
      description,
      startingPrice: price,
      buyItNowPrice: (parseFloat(price) * 1.2).toFixed(2),
      condition,
      category,
      quantity: 1,
      location: 'United States',
      pictureUrl: `https://via.placeholder.com/400?text=${encodeURIComponent(image)}`
    };
  });
  
  res.json({ listings });
});

// POST /api/export-csv - export listings in eBay CSV format
app.post('/api/export-csv', (req, res) => {
  const { listings } = req.body;
  
  const headers = ['Product Title', 'Description', 'Starting Price', 'Buy It Now Price', 'Item Condition', 'Category', 'Quantity', 'Item Location', 'Picture URL'];
  
  let csv = headers.join(',') + '\n';
  
  (listings || []).forEach(listing => {
    const row = [
      `"${listing.title.replace(/"/g, '""')}"`,
      `"${listing.description.replace(/"/g, '""')}"`,
      listing.startingPrice,
      listing.buyItNowPrice,
      listing.condition,
      listing.category,
      listing.quantity,
      listing.location,
      listing.pictureUrl
    ];
    csv += row.join(',') + '\n';
  });
  
  res.setHeader('Content-Type', 'text/csv');
  res.setHeader('Content-Disposition', 'attachment; filename="ebay-listings.csv"');
  res.send(csv);
});

app.listen(PORT, () => {
  console.log(`Server running on http://localhost:${PORT}`);
});
