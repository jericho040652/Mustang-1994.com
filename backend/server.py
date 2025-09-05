from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime
import json
import base64


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class Game(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    category: str
    description: str
    icon: str  # base64 encoded icon
    game_type: str  # memory, puzzle, arcade, etc.
    difficulty: str  # easy, medium, hard
    config: Dict[str, Any] = {}  # Game-specific configuration
    created_at: datetime = Field(default_factory=datetime.utcnow)

class GameCreate(BaseModel):
    name: str
    category: str
    description: str
    icon: str
    game_type: str
    difficulty: str
    config: Dict[str, Any] = {}

class GameScore(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    game_id: str
    player_name: str
    score: int
    level_reached: Optional[int] = None
    time_taken: Optional[int] = None  # in seconds
    created_at: datetime = Field(default_factory=datetime.utcnow)

class GameScoreCreate(BaseModel):
    game_id: str
    player_name: str
    score: int
    level_reached: Optional[int] = None
    time_taken: Optional[int] = None

class Category(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: str
    icon: str
    game_count: int = 0

# Game Management Endpoints
@api_router.get("/")
async def root():
    return {"message": "Mobile Games Hub API"}

@api_router.get("/games", response_model=List[Game])
async def get_games(category: Optional[str] = None, game_type: Optional[str] = None, limit: int = 50):
    query = {}
    if category:
        query["category"] = category
    if game_type:
        query["game_type"] = game_type
    
    games = await db.games.find(query).limit(limit).to_list(limit)
    return [Game(**game) for game in games]

@api_router.get("/games/{game_id}", response_model=Game)
async def get_game(game_id: str):
    game = await db.games.find_one({"id": game_id})
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    return Game(**game)

@api_router.post("/games", response_model=Game)
async def create_game(game_data: GameCreate):
    game_dict = game_data.dict()
    game = Game(**game_dict)
    await db.games.insert_one(game.dict())
    return game

@api_router.get("/categories", response_model=List[Category])
async def get_categories():
    categories = await db.categories.find().to_list(100)
    return [Category(**category) for category in categories]

@api_router.post("/categories", response_model=Category)
async def create_category(name: str, description: str, icon: str):
    category = Category(name=name, description=description, icon=icon)
    await db.categories.insert_one(category.dict())
    return category

# Score Management Endpoints
@api_router.post("/scores", response_model=GameScore)
async def create_score(score_data: GameScoreCreate):
    score_dict = score_data.dict()
    score = GameScore(**score_dict)
    await db.scores.insert_one(score.dict())
    return score

@api_router.get("/scores/{game_id}", response_model=List[GameScore])
async def get_game_scores(game_id: str, limit: int = 10):
    scores = await db.scores.find({"game_id": game_id}).sort("score", -1).limit(limit).to_list(limit)
    return [GameScore(**score) for score in scores]

@api_router.get("/leaderboard", response_model=List[GameScore])
async def get_leaderboard(limit: int = 50):
    scores = await db.scores.find().sort("score", -1).limit(limit).to_list(limit)
    return [GameScore(**score) for score in scores]

# Game Statistics
@api_router.get("/stats")
async def get_stats():
    total_games = await db.games.count_documents({})
    total_scores = await db.scores.count_documents({})
    categories = await db.categories.count_documents({})
    
    return {
        "total_games": total_games,
        "total_scores": total_scores,
        "total_categories": categories,
        "games_by_category": await get_games_by_category(),
        "games_by_type": await get_games_by_type()
    }

async def get_games_by_category():
    pipeline = [
        {"$group": {"_id": "$category", "count": {"$sum": 1}}},
        {"$project": {"category": "$_id", "count": 1, "_id": 0}}
    ]
    result = await db.games.aggregate(pipeline).to_list(100)
    return {item["category"]: item["count"] for item in result}

async def get_games_by_type():
    pipeline = [
        {"$group": {"_id": "$game_type", "count": {"$sum": 1}}},
        {"$project": {"type": "$_id", "count": 1, "_id": 0}}
    ]
    result = await db.games.aggregate(pipeline).to_list(100)
    return {item["type"]: item["count"] for item in result}

# Initialize sample games
@api_router.post("/initialize-games")
async def initialize_sample_games():
    # Check if games already exist
    existing_games = await db.games.count_documents({})
    if existing_games > 0:
        return {"message": f"Games already initialized. Found {existing_games} games."}
    
    sample_games = generate_sample_games()
    await db.games.insert_many([game.dict() for game in sample_games])
    
    return {"message": f"Initialized {len(sample_games)} games successfully"}

def generate_sample_games():
    """Generate 1000+ game variations"""
    games = []
    
    # Memory Games (200 variations)
    memory_themes = ["Animals", "Colors", "Numbers", "Shapes", "Fruits", "Vehicles", "Space", "Ocean", "Forest", "Food"]
    memory_difficulties = ["Easy", "Medium", "Hard", "Expert"]
    memory_grid_sizes = [2, 3, 4, 5, 6]
    
    game_id = 1
    for theme in memory_themes:
        for difficulty in memory_difficulties:
            for grid_size in memory_grid_sizes:
                games.append(Game(
                    name=f"Memory {theme} {difficulty}",
                    category="Memory",
                    description=f"Match pairs of {theme.lower()} cards in a {grid_size}x{grid_size} grid",
                    icon=generate_memory_icon(theme, difficulty),
                    game_type="memory",
                    difficulty=difficulty.lower(),
                    config={
                        "theme": theme,
                        "grid_size": grid_size,
                        "card_count": grid_size * grid_size,
                        "max_time": 60 + (grid_size * 10)
                    }
                ))
                game_id += 1
    
    # Puzzle Games (200 variations)
    puzzle_types = ["Sliding", "Jigsaw", "Block", "Rotation", "Pattern"]
    puzzle_sizes = [3, 4, 5, 6, 8, 9, 12, 16]
    puzzle_themes = ["Nature", "Cities", "Abstract", "Animals", "Art"]
    
    for puzzle_type in puzzle_types:
        for size in puzzle_sizes:
            for theme in puzzle_themes:
                games.append(Game(
                    name=f"{puzzle_type} Puzzle {size}x{size}",
                    category="Puzzle",
                    description=f"Solve a {size}x{size} {puzzle_type.lower()} puzzle with {theme.lower()} theme",
                    icon=generate_puzzle_icon(puzzle_type, theme),
                    game_type="puzzle",
                    difficulty="medium" if size <= 6 else "hard",
                    config={
                        "puzzle_type": puzzle_type,
                        "size": size,
                        "theme": theme,
                        "pieces": size * size,
                        "hints_available": 3
                    }
                ))
                game_id += 1
    
    # Arcade Games (200 variations)
    arcade_types = ["Snake", "Tetris", "Pong", "Breakout", "Space Shooter", "Frogger", "Pac-Man", "Asteroids"]
    arcade_speeds = ["Slow", "Normal", "Fast", "Extreme"]
    arcade_themes = ["Classic", "Neon", "Retro", "Modern", "Space", "Ocean", "Forest", "Desert"]
    
    for arcade_type in arcade_types:
        for speed in arcade_speeds:
            for theme in arcade_themes:
                games.append(Game(
                    name=f"{arcade_type} {speed} {theme}",
                    category="Arcade",
                    description=f"Play {arcade_type} with {speed.lower()} speed and {theme.lower()} theme",
                    icon=generate_arcade_icon(arcade_type, theme),
                    game_type="arcade",
                    difficulty=speed.lower(),
                    config={
                        "arcade_type": arcade_type,
                        "speed": speed,
                        "theme": theme,
                        "lives": 3,
                        "power_ups": True
                    }
                ))
                game_id += 1
    
    # Word Games (150 variations)
    word_types = ["Crossword", "Word Search", "Anagram", "Hangman", "Word Chain"]
    word_difficulties = ["Easy", "Medium", "Hard"]
    word_categories = ["Animals", "Countries", "Food", "Sports", "Movies", "Science", "History", "Technology", "Music", "Art"]
    
    for word_type in word_types:
        for difficulty in word_difficulties:
            for category in word_categories:
                games.append(Game(
                    name=f"{word_type} {difficulty} {category}",
                    category="Word",
                    description=f"Play {word_type.lower()} with {difficulty.lower()} {category.lower()} words",
                    icon=generate_word_icon(word_type, category),
                    game_type="word",
                    difficulty=difficulty.lower(),
                    config={
                        "word_type": word_type,
                        "category": category,
                        "word_count": 10 + (len(difficulty) * 5),
                        "time_limit": 300
                    }
                ))
                game_id += 1
    
    # Math Games (100 variations)
    math_types = ["Addition", "Subtraction", "Multiplication", "Division", "Mixed"]
    math_ranges = ["1-10", "1-50", "1-100", "1-1000"]
    math_modes = ["Speed", "Accuracy", "Challenge", "Practice"]
    
    for math_type in math_types:
        for range_val in math_ranges:
            for mode in math_modes:
                games.append(Game(
                    name=f"{math_type} {range_val} {mode}",
                    category="Math",
                    description=f"Practice {math_type.lower()} with numbers {range_val} in {mode.lower()} mode",
                    icon=generate_math_icon(math_type, mode),
                    game_type="math",
                    difficulty="easy" if "1-10" in range_val else "medium" if "1-50" in range_val else "hard",
                    config={
                        "math_type": math_type,
                        "number_range": range_val,
                        "mode": mode,
                        "questions": 20,
                        "time_per_question": 10
                    }
                ))
                game_id += 1
    
    # Strategy Games (100 variations)
    strategy_types = ["Chess Puzzles", "Checkers", "Connect Four", "Tic Tac Toe", "Reversi"]
    strategy_levels = ["Beginner", "Intermediate", "Advanced", "Master"]
    strategy_variants = ["Classic", "Speed", "Puzzle", "Tournament", "Practice"]
    
    for strategy_type in strategy_types:
        for level in strategy_levels:
            for variant in strategy_variants:
                games.append(Game(
                    name=f"{strategy_type} {level} {variant}",
                    category="Strategy",
                    description=f"Play {strategy_type.lower()} at {level.lower()} level in {variant.lower()} mode",
                    icon=generate_strategy_icon(strategy_type, level),
                    game_type="strategy",
                    difficulty=level.lower(),
                    config={
                        "strategy_type": strategy_type,
                        "ai_level": level,
                        "variant": variant,
                        "time_control": "10+5" if variant == "Speed" else "unlimited"
                    }
                ))
                game_id += 1
    
    # Card Games (50 variations)
    card_types = ["Solitaire", "Hearts", "Spades", "Bridge", "Poker"]
    card_variants = ["Classic", "Spider", "FreeCell", "Pyramid", "Golf", "Clock", "Accordion", "Canfield", "Forty Thieves", "Yukon"]
    
    for card_type in card_types:
        for variant in card_variants:
            games.append(Game(
                name=f"{card_type} {variant}",
                category="Card",
                description=f"Play {card_type.lower()} in {variant.lower()} variant",
                icon=generate_card_icon(card_type, variant),
                game_type="card",
                difficulty="medium",
                config={
                    "card_type": card_type,
                    "variant": variant,
                    "deck_count": 1 if "Spider" not in variant else 2,
                    "auto_move": True
                }
            ))
            game_id += 1
    
    return games[:1000]  # Return exactly 1000 games

def generate_memory_icon(theme, difficulty):
    """Generate base64 icon for memory games"""
    colors = {
        "Easy": "#4CAF50",    # Green
        "Medium": "#FF9800",  # Orange  
        "Hard": "#F44336",    # Red
        "Expert": "#9C27B0"   # Purple
    }
    
    # Simple SVG icon
    svg = f'''<svg width="64" height="64" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
        <rect width="64" height="64" rx="8" fill="{colors[difficulty]}"/>
        <rect x="8" y="8" width="48" height="48" rx="4" fill="white" opacity="0.9"/>
        <rect x="12" y="12" width="18" height="18" rx="2" fill="{colors[difficulty]}" opacity="0.7"/>
        <rect x="34" y="12" width="18" height="18" rx="2" fill="{colors[difficulty]}" opacity="0.7"/>
        <rect x="12" y="34" width="18" height="18" rx="2" fill="{colors[difficulty]}" opacity="0.7"/>
        <rect x="34" y="34" width="18" height="18" rx="2" fill="{colors[difficulty]}" opacity="0.7"/>
        <text x="32" y="58" text-anchor="middle" font-family="Arial" font-size="8" fill="white">M</text>
    </svg>'''
    return f"data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}"

def generate_puzzle_icon(puzzle_type, theme):
    """Generate base64 icon for puzzle games"""
    colors = {
        "Nature": "#4CAF50",
        "Cities": "#607D8B", 
        "Abstract": "#E91E63",
        "Animals": "#FF9800",
        "Art": "#9C27B0"
    }
    
    svg = f'''<svg width="64" height="64" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
        <rect width="64" height="64" rx="8" fill="{colors[theme]}"/>
        <path d="M8 8 L32 8 L32 32 L8 32 Z" fill="white" opacity="0.9"/>
        <path d="M32 8 L56 8 L56 32 L32 32 Z" fill="white" opacity="0.7"/>
        <path d="M8 32 L32 32 L32 56 L8 56 Z" fill="white" opacity="0.7"/>
        <path d="M32 32 L56 32 L56 56 L32 56 Z" fill="white" opacity="0.5"/>
        <text x="32" y="58" text-anchor="middle" font-family="Arial" font-size="8" fill="white">P</text>
    </svg>'''
    return f"data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}"

def generate_arcade_icon(arcade_type, theme):
    """Generate base64 icon for arcade games"""
    colors = {
        "Classic": "#000000",
        "Neon": "#00FF00",
        "Retro": "#FF6B35", 
        "Modern": "#2196F3",
        "Space": "#673AB7",
        "Ocean": "#00BCD4",
        "Forest": "#4CAF50",
        "Desert": "#FF9800"
    }
    
    svg = f'''<svg width="64" height="64" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
        <rect width="64" height="64" rx="8" fill="{colors[theme]}"/>
        <circle cx="32" cy="32" r="20" fill="white" opacity="0.9"/>
        <polygon points="32,16 40,28 24,28" fill="{colors[theme]}"/>
        <rect x="28" y="32" width="8" height="16" fill="{colors[theme]}"/>
        <text x="32" y="58" text-anchor="middle" font-family="Arial" font-size="8" fill="white">A</text>
    </svg>'''
    return f"data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}"

def generate_word_icon(word_type, category):
    """Generate base64 icon for word games"""
    colors = {
        "Animals": "#FF9800",
        "Countries": "#2196F3", 
        "Food": "#4CAF50",
        "Sports": "#F44336",
        "Movies": "#9C27B0",
        "Science": "#00BCD4",
        "History": "#795548",
        "Technology": "#607D8B",
        "Music": "#E91E63",
        "Art": "#FF5722"
    }
    
    svg = f'''<svg width="64" height="64" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
        <rect width="64" height="64" rx="8" fill="{colors[category]}"/>
        <rect x="8" y="16" width="48" height="4" fill="white" opacity="0.9"/>
        <rect x="8" y="24" width="40" height="4" fill="white" opacity="0.9"/>
        <rect x="8" y="32" width="44" height="4" fill="white" opacity="0.9"/>
        <rect x="8" y="40" width="36" height="4" fill="white" opacity="0.9"/>
        <text x="32" y="58" text-anchor="middle" font-family="Arial" font-size="8" fill="white">W</text>
    </svg>'''
    return f"data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}"

def generate_math_icon(math_type, mode):
    """Generate base64 icon for math games"""
    colors = {
        "Speed": "#F44336",
        "Accuracy": "#4CAF50",
        "Challenge": "#FF9800", 
        "Practice": "#2196F3"
    }
    
    symbols = {
        "Addition": "+",
        "Subtraction": "−",
        "Multiplication": "×",
        "Division": "÷",
        "Mixed": "±"
    }
    
    svg = f'''<svg width="64" height="64" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
        <rect width="64" height="64" rx="8" fill="{colors[mode]}"/>
        <circle cx="32" cy="32" r="24" fill="white" opacity="0.9"/>
        <text x="32" y="40" text-anchor="middle" font-family="Arial" font-size="24" fill="{colors[mode]}">{symbols[math_type]}</text>
        <text x="32" y="58" text-anchor="middle" font-family="Arial" font-size="8" fill="white">M</text>
    </svg>'''
    return f"data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}"

def generate_strategy_icon(strategy_type, level):
    """Generate base64 icon for strategy games"""
    colors = {
        "Beginner": "#4CAF50",
        "Intermediate": "#FF9800",
        "Advanced": "#F44336",
        "Master": "#9C27B0"
    }
    
    svg = f'''<svg width="64" height="64" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
        <rect width="64" height="64" rx="8" fill="{colors[level]}"/>
        <rect x="8" y="8" width="48" height="48" fill="white" opacity="0.9"/>
        <rect x="12" y="12" width="8" height="8" fill="{colors[level]}"/>
        <rect x="28" y="12" width="8" height="8" fill="white"/>
        <rect x="44" y="12" width="8" height="8" fill="{colors[level]}"/>
        <rect x="12" y="28" width="8" height="8" fill="white"/>
        <rect x="28" y="28" width="8" height="8" fill="{colors[level]}"/>
        <rect x="44" y="28" width="8" height="8" fill="white"/>
        <rect x="12" y="44" width="8" height="8" fill="{colors[level]}"/>
        <rect x="28" y="44" width="8" height="8" fill="white"/>
        <rect x="44" y="44" width="8" height="8" fill="{colors[level]}"/>
        <text x="32" y="58" text-anchor="middle" font-family="Arial" font-size="8" fill="white">S</text>
    </svg>'''
    return f"data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}"

def generate_card_icon(card_type, variant):
    """Generate base64 icon for card games"""
    colors = ["#F44336", "#000000", "#4CAF50", "#2196F3"]
    color = colors[hash(variant) % len(colors)]
    
    svg = f'''<svg width="64" height="64" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
        <rect width="64" height="64" rx="8" fill="{color}"/>
        <rect x="8" y="12" width="16" height="24" rx="2" fill="white"/>
        <rect x="28" y="16" width="16" height="24" rx="2" fill="white" opacity="0.9"/>
        <rect x="40" y="20" width="16" height="24" rx="2" fill="white" opacity="0.8"/>
        <text x="32" y="58" text-anchor="middle" font-family="Arial" font-size="8" fill="white">C</text>
    </svg>'''
    return f"data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}"

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()