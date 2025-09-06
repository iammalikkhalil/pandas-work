import pandas as pd
import re
from fuzzywuzzy import fuzz

def normalize_arabic_text(text):
    """
    Basic Arabic text normalization - remove diacritics and normalize characters
    """
    if pd.isna(text):
        return ""
    
    text = str(text)
    
    # Remove Arabic diacritics (tashkeel)
    diacritics = r'[\u064B-\u065F\u0670]'
    text = re.sub(diacritics, '', text)
    
    # Normalize Alef variations to standard Alef
    text = text.replace('آ', 'ا').replace('أ', 'ا').replace('إ', 'ا').replace('ٱ', 'ا')
    
    # Normalize Yeh and Te Marbuta
    text = text.replace('ى', 'ي').replace('ة', 'ه')
    
    # Remove punctuation and special characters
    text = re.sub(r'[^\w\s]', '', text)
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text

def preprocess_arabic_text(text):
    """
    Preprocess Arabic text for comparison
    """
    text = normalize_arabic_text(text)
    return text

def compare_zikrs(db_csv, collection_csv, similarity_threshold=80):
    """
    Compare two CSV files of zikrs based on Arabic text similarity
    """
    # Read CSV files
    db_df = pd.read_csv(db_csv)
    collection_df = pd.read_csv(collection_csv)
    
    # Get the Arabic text column (assuming it's the 2nd column, index 1)
    db_arabic_col = db_df.columns[1]
    collection_arabic_col = collection_df.columns[1]
    
    # Preprocess Arabic text in both datasets
    db_df['processed_text'] = db_df[db_arabic_col].apply(preprocess_arabic_text)
    collection_df['processed_text'] = collection_df[collection_arabic_col].apply(preprocess_arabic_text)
    
    similar_zikrs = []
    non_similar_collection_zikrs = []
    missing_db_zikrs = []  # DB zikrs not found in collection
    
    # Track which DB zikrs were matched
    db_matched = [False] * len(db_df)
    
    # Compare each zikr from collection with all zikrs in database
    for collection_idx, collection_row in collection_df.iterrows():
        collection_text = collection_row['processed_text']
        max_similarity = 0
        best_match_index = -1
        
        for db_index, db_row in db_df.iterrows():
            db_text = db_row['processed_text']
            
            # Calculate similarity score
            similarity = fuzz.ratio(collection_text, db_text)
            
            if similarity > max_similarity:
                max_similarity = similarity
                best_match_index = db_index
        
        # Store the result
        if max_similarity >= similarity_threshold and best_match_index != -1:
            # Mark this DB zikr as matched
            db_matched[best_match_index] = True
            
            similar_zikrs.append({
                'collection_index': collection_idx,
                'db_index': best_match_index,
                'similarity_score': max_similarity,
                'collection_arabic_text': collection_row[collection_arabic_col],
                'db_arabic_text': db_df.iloc[best_match_index][db_arabic_col],
                'collection_data': collection_row.drop('processed_text').to_dict(),
                'db_data': db_df.iloc[best_match_index].drop('processed_text').to_dict()
            })
        else:
            non_similar_collection_zikrs.append({
                'collection_index': collection_idx,
                'similarity_score': max_similarity,
                'collection_arabic_text': collection_row[collection_arabic_col],
                'collection_data': collection_row.drop('processed_text').to_dict()
            })
    
    # Find DB zikrs that were not matched by any collection zikr
    for db_index, matched in enumerate(db_matched):
        if not matched:
            missing_db_zikrs.append({
                'db_index': db_index,
                'db_arabic_text': db_df.iloc[db_index][db_arabic_col],
                'db_data': db_df.iloc[db_index].drop('processed_text').to_dict()
            })
    
    return similar_zikrs, non_similar_collection_zikrs, missing_db_zikrs

def create_output_dataframes(similar_zikrs, non_similar_collection, missing_db, collection_columns, db_columns):
    """
    Create DataFrames for output CSVs
    """
    # 1. Similar zikrs (matches between collection and db)
    similar_data = []
    for item in similar_zikrs:
        # Collection data
        row = [item['collection_data'].get(col, '') for col in collection_columns]
        # Similarity score
        row.append(item['similarity_score'])
        # DB data
        row.extend([item['db_data'].get(col, '') for col in db_columns])
        similar_data.append(row)
    
    similar_columns = collection_columns + ['similarity_score'] + db_columns
    similar_df = pd.DataFrame(similar_data, columns=similar_columns)
    
    # 2. Non-similar collection zikrs (in collection but not in db)
    non_similar_data = []
    for item in non_similar_collection:
        row = [item['collection_data'].get(col, '') for col in collection_columns]
        row.append(item['similarity_score'])
        non_similar_data.append(row)
    
    non_similar_columns = collection_columns + ['similarity_score']
    non_similar_df = pd.DataFrame(non_similar_data, columns=non_similar_columns)
    
    # 3. Missing DB zikrs (in db but not in collection)
    missing_data = []
    for item in missing_db:
        row = [item['db_data'].get(col, '') for col in db_columns]
        missing_data.append(row)
    
    missing_df = pd.DataFrame(missing_data, columns=db_columns)
    
    return similar_df, non_similar_df, missing_df

def main():
    # File paths
    db_csv = "db.csv"
    collection_csv = "myCollection.csv"
    
    # Read original dataframes to get column names
    db_df = pd.read_csv(db_csv)
    collection_df = pd.read_csv(collection_csv)
    
    # Get original column names
    db_columns = list(db_df.columns)
    collection_columns = list(collection_df.columns)
    
    # Compare zikrs
    similar_zikrs, non_similar_collection, missing_db = compare_zikrs(db_csv, collection_csv, similarity_threshold=80)
    
    # Create output DataFrames
    similar_df, non_similar_df, missing_df = create_output_dataframes(
        similar_zikrs, non_similar_collection, missing_db, collection_columns, db_columns
    )
    
    # Save results
    similar_df.to_csv("similar_zikrs.csv", index=False, encoding='utf-8-sig')
    non_similar_df.to_csv("non_similar_collection_zikrs.csv", index=False, encoding='utf-8-sig')
    missing_df.to_csv("missing_db_zikrs.csv", index=False, encoding='utf-8-sig')
    
    print(f"Similar zikrs (matches): {len(similar_df)}")
    print(f"Non-similar collection zikrs (in collection but not in db): {len(non_similar_df)}")
    print(f"Missing DB zikrs (in db but not in collection): {len(missing_df)}")
    print("Results saved to:")
    print("- 'similar_zikrs.csv' (matches between both files)")
    print("- 'non_similar_collection_zikrs.csv' (only in collection)")
    print("- 'missing_db_zikrs.csv' (only in database)")

if __name__ == "__main__":
    main()