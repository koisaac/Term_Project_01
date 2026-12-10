# StyleFinder — AI Fashion Search

StyleFinder is a web app that finds similar products from a photo of a garment or outfit. It isolates clothing in the photo and searches Google Shopping using attributes such as garment type, color, material, and pattern. It ranks products by visual similarity and groups them by clothing type, with product names, prices, retailers, and links.

## Development Environment

| Component | Stack |
| --- | --- |
| Python | Python 3.12 in the `dl2_team` Conda environment |
| Backend | Flask, Requests, python-dotenv |
| Frontend | HTML, CSS, JavaScript |
| Image processing and model inference | Pillow, PyTorch, Hugging Face Transformers |
| Product search | SerpApi's Google Shopping API (`hl=en`, `gl=us`) |

The Conda environment and Python version are defined in [`environment.yml`](environment.yml). Python package versions are pinned in [`requirements.txt`](requirements.txt).

## AI Models and Search Pipeline

1. **SegFormer B2** classifies individual pixels to identify tops and bottoms, including pants and skirts. The app crops the detected regions and replaces the background around each garment with white. [Hugging Face model card (`mattmdjaga/segformer_b2_clothes`)](https://huggingface.co/mattmdjaga/segformer_b2_clothes)
2. **FashionCLIP** compares each crop with predefined text descriptions to estimate attributes such as garment type, color, material, pattern, and fit. [Hugging Face model card (`patrickjohncyh/fashion-clip`)](https://huggingface.co/patrickjohncyh/fashion-clip)
3. The app combines the estimated attributes into English search queries and fetches product candidates from Google Shopping in the US through SerpApi. [SerpApi Google Shopping API documentation](https://serpapi.com/google-shopping-api)
4. The app uses FashionCLIP to encode garment crops and product thumbnails as vectors, then ranks the products by cosine similarity. It returns up to five products per query.

Both models run locally with pretrained weights. PyTorch uses a CUDA GPU when available and falls back to the CPU. The app downloads each model from Hugging Face the first time it needs it if the files are missing from the local cache. Model downloads and product searches require an internet connection.

## Setup and Usage

### 1. Set up the development environment

Open a terminal with Conda available and run these commands from the project root, where `app.py` is located.

```sh
conda env create -f environment.yml
conda activate dl2_team
python -m pip install -r requirements.txt
```

If the `dl2_team` environment already exists, start with `conda activate dl2_team`.

### 2. Configure the `.env` file

To enable product search, create a `.env` file in the project root and set `SERPAPI_KEY` to your API key. [Manage your SerpApi API key](https://serpapi.com/manage-api-key)

```dotenv
SERPAPI_KEY=your_serpapi_key_here
```

Git ignores `.env` through `.gitignore`. Restart the Flask server after changing the key.

### 3. Run the web app

```sh
python app.py
```

1. Open the app in your browser at [http://127.0.0.1:5000](http://127.0.0.1:5000/).
2. Select a JPG, PNG, or WebP image, or drag it onto the upload area. The upload screen accepts files up to 10 MB, and the server rejects images larger than 25 million pixels.
3. Click **AI Product Search** to see similar products. Use a clear photo that shows a top or bottom.

### Call the search API directly

With the server running, send a `POST /api/search` request with the image in the `image` field of a `multipart/form-data` body. From Windows PowerShell, run the following command.

```powershell
curl.exe -F "image=@outfit.jpg" http://127.0.0.1:5000/api/search
```

Replace `outfit.jpg` with the path to your image. The JSON response contains a `groups` array. Each group has `category`, `query`, and `products` fields.

## Project Structure

| File | Purpose |
| --- | --- |
| [`app.py`](app.py) | Starts the Flask app and serves the homepage |
| [`routes/api.py`](routes/api.py) | Validates image uploads and handles search requests |
| [`modules/crop_clothes.py`](modules/crop_clothes.py) | Segments and crops clothing with SegFormer |
| [`modules/image_process.py`](modules/image_process.py) | Estimates clothing attributes and computes image similarity with FashionCLIP |
| [`modules/make_keyword.py`](modules/make_keyword.py) | Builds shopping queries from clothing attributes |
| [`modules/search_clothes.py`](modules/search_clothes.py), [`modules/search_products.py`](modules/search_products.py) | Fetches, ranks, and groups product results |
| [`templates/index.html`](templates/index.html) | Displays the image upload form and product results |
